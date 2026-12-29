import csv, io
from datetime import date
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.shortcuts import render, redirect
from django.utils import timezone
from .models import Profile, Employment, Verification, StudentAccount
from .views import allow

COLUMNS = {"Registration Number": ("reg_no", 30), "Name": ("name", 100), "Course": ("course", 80),
           "Department": ("dept", 80), "Email": ("email", 254), "Date of Birth": ("dob", 10), "Batch": ("batch", 4)}
BATCH_YEARS = [str(y) for y in range(2023, 2036)]

def taken(reg):
    return (User.objects.filter(username__iexact=reg).exists()
            or StudentAccount.objects.filter(reg_no__iexact=reg).exists()
            or Profile.objects.filter(login_name__iexact=reg).exists())

def read_csv(upload):
    """Returns (valid rows, error messages). Nothing is saved here."""
    if not upload or not upload.name.lower().endswith(".csv"):
        return [], ["Choose a .csv file."]
    if upload.size > 1024 * 1024:
        return [], ["The file must be smaller than 1 MB."]
    try:
        reader = csv.DictReader(io.StringIO(upload.read().decode("utf-8-sig")))
        headers = {(h or "").strip().lower(): h for h in reader.fieldnames or []}
        missing = [c for c in COLUMNS if c.lower() not in headers]
        if missing:
            return [], ["Missing columns: " + ", ".join(missing)]
        records = list(reader)
    except (UnicodeDecodeError, csv.Error):
        return [], ["The file could not be read. Save it as CSV UTF-8."]
    if len(records) > 500:
        return [], ["Upload at most 500 students per file."]
    rows, errors, seen = [], [], set()
    for line, record in enumerate(records, start=2):
        row = {key: (record.get(headers[col.lower()]) or "").strip() for col, (key, _) in COLUMNS.items()}
        row["reg_no"] = row["reg_no"].upper()
        problems = [f"{col} is missing" for col, (key, _) in COLUMNS.items() if not row[key]]
        problems += [f"{col} is too long" for col, (key, size) in COLUMNS.items() if len(row[key]) > size]
        if row["reg_no"] in seen:
            problems.append("Registration Number is repeated in the file")
        elif row["reg_no"] and taken(row["reg_no"]):
            problems.append("Registration Number already exists")
        seen.add(row["reg_no"])
        if row["email"]:
            try: validate_email(row["email"])
            except ValidationError: problems.append("Email is invalid")
        if row["dob"]:
            try:
                born = date.fromisoformat(row["dob"])
                if len(row["dob"]) != 10 or born >= timezone.localdate(): raise ValueError
            except ValueError:
                problems.append("Date of Birth must be a past date as YYYY-MM-DD")
                if row["batch"] and row["batch"] not in BATCH_YEARS:
                   problems.append("Batch must be a year from 2023 to 2035")
        if problems: errors.append(f"Row {line}: " + "; ".join(problems))
        else: rows.append(row)
    return rows, errors

@allow("admin")
def admin_home(request):
    return render(request, "portal/admin_home.html")

@allow("admin")
def upload_students(request):
    context = {}
    if request.method == "POST" and request.POST.get("action") == "confirm":
        data = request.session.pop("upload", None)
        if not data:
            messages.error(request, "Nothing to save. Upload the file again.")
            return redirect("upload_students")
        created = 0
        with transaction.atomic():
            for row in data["rows"]:
                if taken(row["reg_no"]): continue      # checked again: never duplicate
                user = User.objects.create_user(row["reg_no"], row["email"], row["reg_no"])  # password is hashed
                StudentAccount.objects.create(user=user,
                    **{k: row[k] for k in ("reg_no", "name", "course", "dept", "dob", "batch")})
                created += 1
        messages.success(request, f"{created} student accounts created.")
        return redirect("upload_students")
    if request.method == "POST":
        request.session.pop("upload", None)
        rows, errors = read_csv(request.FILES.get("file"))
        if rows: request.session["upload"] = {"rows": rows}
        context.update(rows=rows, errors=errors)
    context["students"] = StudentAccount.objects.select_related("user").order_by("batch", "reg_no")
    return render(request, "portal/upload_students.html", context)
    
def eligible(batch):
    return StudentAccount.objects.filter(batch=batch, promoted_at=None, is_first_login=False,
                                         user__is_active=True, user__profile=None)

@allow("admin")
def promote(request):
    if request.method == "POST":
        batch = request.POST.get("batch", "")
        if batch not in BATCH_YEARS:
            messages.error(request, "Select a batch.")
            return redirect("promote")
        with transaction.atomic():       # all or nothing
            students = list(eligible(batch).select_related("user"))
            for s in students:
                p = Profile.objects.create(user=s.user, login_name=s.user.username.lower(), name=s.name,
                    course=s.course, dept=s.dept, batch=s.batch, dob=s.dob)
                Employment.objects.create(profile=p, employed=False, current_status="Not updated")
                Verification.objects.create(user=s.user, status="approved", admin=request.user, date=timezone.now())
                s.promoted_at = timezone.now()
                s.save(update_fields=["promoted_at"])
        skipped = StudentAccount.objects.filter(batch=batch, promoted_at=None).count()
        messages.success(request, f"Batch {batch}: {len(students)} promoted to Alumni, {skipped} skipped (first login not completed or inactive).")
        return redirect("promote")
    batches = StudentAccount.objects.exclude(batch="").values_list("batch", flat=True).order_by("batch").distinct()
    return render(request, "portal/promote.html", {"batches": batches})