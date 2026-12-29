from django.utils import timezone
from django.conf import settings
from django.db import models
User = settings.AUTH_USER_MODEL   # username = Reg. No.; password is hashed by Django

class Profile(models.Model):
    user = models.OneToOneField(User, models.CASCADE, related_name="profile")
    name = models.CharField("Name", max_length=100)
    course = models.CharField("Course", max_length=80)
    dept = models.CharField("Dept", max_length=80)
    batch = models.CharField("Batch", max_length=20)
    dob = models.DateField("Date of Birth")
    picture = models.ImageField("Profile Picture", upload_to="avatars/", blank=True)
    login_name = models.CharField("Username", max_length=30, unique=True, null=True, blank=True)
    about = models.TextField("About", max_length=1000, blank=True)
    location = models.CharField("Location", max_length=100, blank=True)
    skills = models.CharField("Skills", max_length=300, blank=True)
    linkedin = models.URLField("LinkedIn URL", blank=True)
    def __str__(self): return self.name

class Employment(models.Model):
    profile = models.OneToOneField(Profile, models.CASCADE, related_name="employment")
    employed = models.BooleanField()
    job = models.CharField(max_length=100, blank=True)
    org = models.CharField(max_length=100, blank=True)
    current_status = models.CharField(max_length=100, blank=True)

class Verification(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"; APPROVED = "approved"; REJECTED = "rejected"
    user = models.OneToOneField(User, models.CASCADE, related_name="verification")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    admin = models.ForeignKey(User, models.SET_NULL, null=True, blank=True, related_name="+")
    rejection_reason = models.TextField(blank=True, null=True)
    date = models.DateTimeField(null=True, blank=True)

KINDS = {"support":"Student support", "equipment":"Equipment sponsorships", "contributions":"Contributions", "events":"Events", "careers":"Career opportunities"}

class Activity(models.Model):
    kind = models.CharField(max_length=20, choices=list(KINDS.items()))
    title = models.CharField(max_length=120)
    details = models.TextField()
    date = models.DateField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created"]
    def __str__(self): return self.title

class Response(models.Model):
    activity = models.ForeignKey(Activity, models.CASCADE)
    user = models.ForeignKey(User, models.CASCADE)
    amount = models.DecimalField("Pledge amount (₹, optional)", max_digits=10, decimal_places=2, null=True, blank=True, validators=[])
    message = models.CharField(max_length=300)
    created = models.DateTimeField(auto_now_add=True)

class StudentAccount(models.Model):
    """Created only by the Admin's bulk upload (to be built). There is no public student registration."""
    user = models.OneToOneField(User, models.CASCADE, related_name="student")
    reg_no = models.CharField(max_length=30, unique=True)
    is_first_login = models.BooleanField(default=True)
    name = models.CharField(max_length=100, blank=True)
    course = models.CharField(max_length=80, blank=True)
    dept = models.CharField(max_length=80, blank=True)
    batch = models.CharField(max_length=20, blank=True)
    dob = models.DateField(null=True, blank=True)
    promoted_at = models.DateTimeField(null=True, blank=True)


class Experience(models.Model):
    TYPES = [(t, t) for t in ("Full-time", "Part-time", "Internship", "Self-employed", "Contract", "Freelance")]
    profile = models.ForeignKey(Profile, models.CASCADE, related_name="experiences")
    title = models.CharField("Job Title", max_length=100)
    organisation = models.CharField("Organisation Name", max_length=100)
    employment_type = models.CharField("Employment Type", max_length=20, choices=TYPES)
    start_date = models.DateField("Start Date")
    end_date = models.DateField("End Date", null=True, blank=True)
    is_current = models.BooleanField("Currently Working", default=False)
    description = models.TextField("Job Description", max_length=1000, blank=True)
    class Meta: ordering = ["-is_current", "-start_date"]

class Qualification(models.Model):
    """Qualifications gained AFTER the original college course, which stays on Profile."""
    LEVELS = [(t, t) for t in ("Master's", "PG Diploma", "Diploma", "PhD", "Certificate", "Other")]
    profile = models.ForeignKey(Profile, models.CASCADE, related_name="qualifications")
    level = models.CharField("Qualification Level", max_length=20, choices=LEVELS)
    course = models.CharField("Course / Specialisation", max_length=120)
    institution = models.CharField("Institution Name", max_length=150)
    start_year = models.PositiveSmallIntegerField("Start Year")
    end_year = models.PositiveSmallIntegerField("End Year", null=True, blank=True)
    is_studying = models.BooleanField("Currently Studying", default=False)
    class Meta: ordering = ["-is_studying", "-start_year"]

class Event(models.Model):
    MODES = [("online", "Online"), ("offline", "Offline")]
    AUDIENCES = [("student", "Student"), ("alumni", "Alumni"), ("both", "Both")]
    title = models.CharField("Event Title", max_length=150)
    date = models.DateField("Event Date")
    time = models.TimeField("Start Time")
    end_time = models.TimeField("End Time", null=True, blank=True)
    mode = models.CharField("Event Type", max_length=10, choices=MODES)
    url = models.URLField("Event URL", blank=True)
    location = models.CharField("Event Location", max_length=200, blank=True)
    photo = models.ImageField("Event Photo", upload_to="events/", blank=True)
    host = models.CharField("Event Host", max_length=100)
    host_photo = models.ImageField("Host Photo", upload_to="hosts/", blank=True)
    description = models.TextField("Event Description")
    audience = models.CharField("Target Audience", max_length=10, choices=AUDIENCES)
    class Meta: ordering = ["date", "time"]
    def __str__(self): return self.title

    @classmethod
    def visible_to(cls, user, audience):
        """Upcoming events for one audience, each marked if this user has registered."""
        events = list(cls.objects.filter(audience__in=[audience, "both"], date__gte=timezone.localdate()))
        mine = set(EventRegistration.objects.filter(user=user).values_list("event_id", flat=True))
        for event in events:
            event.registered = event.pk in mine
        return events

class EventRegistration(models.Model):
    event = models.ForeignKey(Event, models.CASCADE, related_name="registrations")
    user = models.ForeignKey(User, models.CASCADE, related_name="event_registrations")
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["created"]
        constraints = [models.UniqueConstraint(fields=["event", "user"], name="one_registration_per_event")]
