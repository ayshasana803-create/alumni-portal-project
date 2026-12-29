from functools import wraps
from django.contrib import messages
from django.contrib.auth import authenticate, login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from .forms import RegisterForm, EditForm, ResponseForm, AccountForm, ExperienceForm, QualificationForm
from .models import Profile, Verification, Activity, Response, Experience, Qualification,Event, KINDS

APPROVED = Q(user__verification__status="approved", user__is_active=True)
SHARED = ("events", "careers")   # students and alumni

def role(user):
    if user.is_staff: return "admin"
    if Profile.objects.filter(APPROVED, user=user).exists(): return "alumni"
    if hasattr(user, "student"): return "student"

def home(user):
    r = role(user)
    if r == "student": return "student_credentials" if user.student.is_first_login else "student_dashboard"
    return {"admin": "admin_home", "alumni": "dashboard"}.get(r, "login")

def allow(*roles):
    def decorate(view):
        @login_required
        @wraps(view)
        def inner(request, *a, **k):
            r = role(request.user)
            if r not in roles or (r == "student" and request.user.student.is_first_login):
                return redirect(home(request.user))
            return view(request, *a, **k)
        return inner
    return decorate

approved_only = allow("alumni")

def login_view(request):
    if request.method == "POST":
        name = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        p = Profile.objects.filter(login_name=name.lower()).select_related("user__verification").first()
        if p and p.user.check_password(password):      # correct username and password
            v = p.user.verification
            if v.status == "approved" and p.user.is_active:
                login(request, p.user)
                return redirect("dashboard")
            if v.status == "rejected":
                messages.error(request, "Your alumni registration has been rejected.")
                messages.error(request, f"Reason: {v.rejection_reason}")
            else:
                messages.warning(request, "Your registration is waiting for admin approval.")
        else:                                          # admin and students
            user = authenticate(request, username=name, password=password)
            if user and role(user):
                login(request, user)
                return redirect(home(user))
            messages.error(request, "Incorrect username or password.")

    pending = False
    pk = request.session.get("pending_id")   # set only in the applicant's own browser
    if pk:
        status = Verification.objects.filter(pk=pk).values_list("status", flat=True).first()
        if status == "pending":
            pending = True
        else:
            request.session.pop("pending_id")  # so the message appears only once
            if status == "approved":
                messages.success(request, "Your alumni registration has been approved! You can now log in using your username and password.")
    return render(request, "portal/login.html", {"pending": pending})

def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        form.save()
        v = Verification.objects.get(user__username=form.cleaned_data["reg_no"])
        request.session["pending_id"] = v.pk
        messages.success(request, "Registration submitted successfully! Waiting for admin approval.")
        return redirect("login")
    return render(request, "portal/register.html", {"form":form})

@allow("admin")
def verification(request):
    if request.method == "POST":
        v = get_object_or_404(Verification, pk=request.POST.get("id"), status="pending")
        action = request.POST.get("action")
        reason = request.POST.get("reason", "").strip()
        if action == "reject" and not reason:
            messages.error(request, "Enter a reason for rejection.")
        elif action in ("accept", "reject"):
            v.status = "approved" if action == "accept" else "rejected"
            v.rejection_reason = reason if action == "reject" else None
            v.admin, v.date = request.user, timezone.now()
            v.save()
            v.user.is_active = action == "accept"      # only approved accounts become active
            v.user.save(update_fields=["is_active"])
            messages.success(request, f"{v.user.username} {v.status}.")
        return redirect("verification")
    rows = Verification.objects.select_related("user__profile__employment")
    return render(request, "portal/verification.html", {"pending": rows.filter(status="pending"),
        "rejected": rows.filter(status="rejected")})

@login_required
def student_credentials(request):
    student = getattr(request.user, "student", None)
    if not student or not student.is_first_login: return redirect(home(request.user))
    form = SetPasswordForm(request.user, request.POST or None)   # password only; username stays the Reg. No.
    if form.is_valid():
        with transaction.atomic():
            user = form.save()
            student.is_first_login = False; student.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Password changed. Keep using your Registration Number as username.")
        return redirect("student_dashboard")
    return render(request, "portal/student_set_credentials.html", {"form": form})

@allow("student")
def student_dashboard(request):
        return render(request, "portal/student_dashboard.html", {"events": Event.visible_to(request.user, "student")})

@approved_only
def dashboard(request):
    q = request.GET.get("q", "").strip()
    people = Profile.objects.filter(APPROVED).order_by("name")
    if q:
        people = people.filter(Q(name__icontains=q) | Q(course__icontains=q) | Q(dept__icontains=q) | Q(batch__icontains=q))
    page = Paginator(people, 12).get_page(request.GET.get("page"))
    return render(request, "portal/dashboard.html", {"page": page, "q": q, "events": Event.visible_to(request.user, "alumni")})

@approved_only
def profile(request, pk):
    p = get_object_or_404(Profile, APPROVED, pk=pk)
    skills = [s.strip() for s in p.skills.split(",") if s.strip()]
    return render(request, "portal/profile.html", {"p": p, "skills": skills})

@approved_only
def edit_profile(request):
    p = request.user.profile      # always your own profile; no ids are taken from the browser
    e = p.employment
    action = request.POST.get("section", "")
    if action in ("delete_experience", "delete_education"):
        entry = (p.experiences if action == "delete_experience" else p.qualifications).first()
        if entry:
            entry.delete()
            messages.success(request, "Entry deleted.")
        return redirect("edit_profile")
    form = EditForm(request.POST if action == "basic" else None, request.FILES if action == "basic" else None,
        user=request.user, initial={"location": p.location, "about": p.about, "email": request.user.email,
        "employed": "yes" if e.employed else "no", "job": e.job, "org": e.org, "current_status": e.current_status})
    if action == "basic" and form.is_valid():
        d = form.cleaned_data
        p.location, p.about = d["location"], d["about"]
        fields = ["location", "about"]
        if request.FILES.get("picture"):
            p.picture = d["picture"]
            fields.append("picture")
        p.save(update_fields=fields)          # protected fields are never written
        for key, value in form.employment().items():
            setattr(e, key, value)
        e.save()
        request.user.email = d["email"]
        request.user.save(update_fields=["email"])
        messages.success(request, "Basic information saved.")
        return redirect("edit_profile")

    # One entry each: saving always updates the existing one, so there are no duplicates.
    current = {"title": e.job, "organisation": e.org, "is_current": True} if e.employed and not p.experiences.exists() else {}
    experience_form = ExperienceForm(request.POST if action == "experience" else None,
        instance=p.experiences.first() or Experience(profile=p), initial=current)
    education_form = QualificationForm(request.POST if action == "education" else None,
        instance=p.qualifications.first() or Qualification(profile=p))
    for name, entry_form, label in (("experience", experience_form, "Experience"), ("education", education_form, "Education")):
        if action == name and entry_form.is_valid():
            entry_form.save()
            messages.success(request, f"{label} saved.")
            return redirect("edit_profile")
    return render(request, "portal/edit_profile.html", {"form": form, "p": p,
        "experience": p.experiences.first(), "education": p.qualifications.first(),
        "experience_form": experience_form, "education_form": education_form})

@approved_only
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if form.is_valid():
        update_session_auth_hash(request, form.save())   # keeps you logged in
        messages.success(request, "Password changed.")
        return redirect("dashboard")
    return render(request, "portal/change_password.html", {"form": form})

@allow("alumni", "student")
def section(request, kind):
    if kind not in KINDS or (kind not in SHARED and role(request.user) != "alumni"): raise Http404
    form = ResponseForm(request.POST or None)
    if request.method == "POST":
        activity = get_object_or_404(Activity, pk=request.POST.get("activity"), kind=kind)
        if form.is_valid():
            r = form.save(commit=False); r.activity, r.user = activity, request.user; r.save()
            messages.success(request, "Response recorded.")
        else: messages.error(request, "Add a message, and use a positive amount if you pledge one.")
        return redirect("section", kind)
    return render(request, "portal/section.html", {"kind":kind, "title":KINDS[kind], "form":ResponseForm(),
        "items":Activity.objects.filter(kind=kind), "mine":Response.objects.filter(user=request.user, activity__kind=kind).select_related("activity").order_by("-created")})