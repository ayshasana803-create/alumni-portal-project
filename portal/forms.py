from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import SetPasswordForm
from django.db import transaction
from django.utils import timezone
from .models import Profile, Employment, Verification, Response, Experience, Qualification, StudentAccount
from django.contrib.auth.password_validation import validate_password

DEPARTMENTS = [
    "PG Department of Commerce & Management",
    "PG Department of Computer Science",
    "PG Department of English",
    "PG Department of Journalism & Mass Communication",
    "PG Department of Psychology",
    "PG Department of Chemistry",
    "PG Department of Mathematics",
    "PG Department of Arabic",
]
COURSES = ["B.Com Computer Application", "B.Com Finance", "B.Com Co-operation", "B.Com Taxation", "BBA",
           "M.Com (Finance)", "B.Sc. Computer Science", "B.Sc. BCA", "M.Sc. Computer Science",
           "BA English", "MA English", "BA Journalism & Mass Communication",
           "MA Journalism & Mass Communication", "Other"]
BATCHES = [str(year) for year in range(2002, 2027)]

class EmploymentFields(forms.Form):
    email = forms.EmailField(label="Email")
    employed = forms.ChoiceField(label="Are you employed?", choices=[("yes","Yes"),("no","No")], widget=forms.RadioSelect)
    job = forms.CharField(label="Job", required=False, max_length=100)
    org = forms.CharField(label="Org. Name", required=False, max_length=100)
    current_status = forms.CharField(label="Current Status", required=False, max_length=100)
    def clean(self):
        d = super().clean()
        yes = d.get("employed") == "yes"
        for f in (("job","org") if yes else ("current_status",)):
            if d.get("employed") and not d.get(f): self.add_error(f, "This field is required.")
        for f in (("current_status",) if yes else ("job","org")): d[f] = ""
        return d
    def employment(self):
        d = self.cleaned_data
        return dict(employed=d["employed"]=="yes", job=d["job"], org=d["org"], current_status=d["current_status"])

class RegisterForm(EmploymentFields):
    name = forms.CharField(label="Full Name", max_length=100)
    reg_no = forms.CharField(label="Registration Number", max_length=30)
    course = forms.ChoiceField(label="Course", choices=[("", "Select course")] + [(c, c) for c in COURSES])
    dept = forms.ChoiceField(label="Department", choices=[("", "Select department")] + [(d, d) for d in DEPARTMENTS])
    dob = forms.DateField(label="Date of Birth", widget=forms.DateInput(attrs={"type":"date"}))
    batch = forms.ChoiceField(label="Batch", choices=[("", "Select batch")] + [(y, y) for y in BATCHES])
    username = forms.CharField(label="Username", max_length=30)
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput, strip=False)
    password2 = forms.CharField(label="Confirm Password", widget=forms.PasswordInput, strip=False)
    field_order = ["name","reg_no","course","dept","dob","email","batch","employed","job","org","current_status","username","password1","password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["job"].label = "Job Title"
        self.fields["org"].label = "Organisation Name"

    def clean_reg_no(self):
        r = self.cleaned_data["reg_no"].strip().upper()
        if StudentAccount.objects.filter(reg_no__iexact=r).exists() or User.objects.filter(login_name__iexact=r).exists():
            raise forms.ValidationError("This registration number is already registered.")
        return r

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email, profile__isnull=False).exists():
            raise forms.ValidationError("An application with this email already exists.")
        return email

    def clean_username(self):
        name = self.cleaned_data["username"].strip().lower()
        if Profile.objects.filter(login_name=name).exists() or User.objects.filter(username__iexact=name).exists():
            raise forms.ValidationError("This username is taken. Try another.")
        return name

    def clean_dob(self):
        d = self.cleaned_data["dob"]
        if d >= timezone.localdate():
            raise forms.ValidationError("Enter a date in the past.")
        return d

    def clean(self):
        d = super().clean()
        first, second = d.get("password1"), d.get("password2")
        if first and second and first != second:
            self.add_error("password2", "The passwords do not match.")
        elif first:
            try:
                validate_password(first, User(username=d.get("username", ""), email=d.get("email", "")))
            except forms.ValidationError as error:
                self.add_error("password1", error)
        return d

    @transaction.atomic
    def save(self):
        d = self.cleaned_data
        u = User(username=d["reg_no"], email=d["email"], is_active=False)
        u.set_password(d["password1"])   # stored as a secure hash, never plain text
        u.save()
        p = Profile.objects.create(user=u, login_name=d["username"], **{k:d[k] for k in ("name","course","dept","batch","dob")})
        Employment.objects.create(profile=p, **self.employment())
        Verification.objects.create(user=u)

class EditForm(EmploymentFields):
    """Basic Information. Name, course, department and Reg. No. are not fields, so posted values are ignored."""
    picture = forms.ImageField(label="Profile Photo", required=False)
    location = forms.CharField(label="Location", required=False, max_length=100)
    about = forms.CharField(label="About", required=False, max_length=1000, widget=forms.Textarea(attrs={"rows":5}))
    field_order = ["picture","location","about","email","employed","job","org","current_status"]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["job"].label = "Job Title"
        self.fields["org"].label = "Organisation Name"

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email, profile__isnull=False).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("Another alumni account uses this email.")
        return email

class ResponseForm(forms.ModelForm):
    class Meta: model = Response; fields = ["amount","message"]
    def clean_amount(self):
        a = self.cleaned_data["amount"]
        if a is not None and a <= 0: raise forms.ValidationError("Enter a positive amount.")
        return a

class AccountForm(SetPasswordForm):
    """New username + password + confirmation, shared validation for alumni and students."""
    username = forms.CharField(label="New Username", max_length=30)
    field_order = ["username", "new_password1", "new_password2"]
    def clean_username(self):
        name = self.cleaned_data["username"].strip().lower()
        if (Profile.objects.filter(login_name=name).exclude(user=self.user).exists()
                or User.objects.filter(username__iexact=name).exclude(pk=self.user.pk).exists()):
            raise forms.ValidationError("This username is taken. Try another.")
        return name


class ExperienceForm(forms.ModelForm):
    class Meta:
        model = Experience
        fields = ["title","organisation","employment_type","start_date","end_date","is_current","description"]
        widgets = {"start_date": forms.DateInput(attrs={"type":"date"}), "end_date": forms.DateInput(attrs={"type":"date"}),
                   "is_current": forms.CheckboxInput(attrs={"data-ends":"id_end_date"}), "description": forms.Textarea(attrs={"rows":4})}

    def clean(self):
        d = super().clean()
        start, end = d.get("start_date"), d.get("end_date")
        if start and start > timezone.localdate():
            self.add_error("start_date", "The start date cannot be in the future.")
        if d.get("is_current"):
            d["end_date"] = None
        elif not end:
            self.add_error("end_date", "Enter an end date or tick Currently Working.")
        elif start and end < start:
            self.add_error("end_date", "The end date is before the start date.")
        return d

class QualificationForm(forms.ModelForm):
    start_year = forms.TypedChoiceField(label="Start Year", coerce=int, empty_value=None)
    end_year = forms.TypedChoiceField(label="End Year", coerce=int, empty_value=None, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        years = [("", "Select year")] + [(y, y) for y in range(timezone.localdate().year, 1949, -1)]
        self.fields["start_year"].choices = self.fields["end_year"].choices = years
    class Meta:
        model = Qualification
        fields = ["level","course","institution","start_year","end_year","is_studying"]
        widgets = {"is_studying": forms.CheckboxInput(attrs={"data-ends":"id_end_year"})}

    def clean(self):
        d = super().clean()
        start, end, year = d.get("start_year"), d.get("end_year"), timezone.localdate().year
        if start and not 1950 <= start <= year:
            self.add_error("start_year", f"Enter a year from 1950 to {year}.")
        if d.get("is_studying"):
            d["end_year"] = None
        elif not end:
            self.add_error("end_year", "Enter an end year or tick Currently Studying.")
        elif start and not start <= end <= year:
            self.add_error("end_year", f"Enter a year from the start year to {year}.")
        return d