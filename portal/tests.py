from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from .models import StudentAccount

PW = "Str0ng-pass-91!"
def link(): return mail.outbox[-1].body.split("http://testserver")[1]

class Roles(TestCase):
    def register(self, reg):
        self.client.post("/register/", dict(name="A",course="BBA",dept="PG Department of English",batch="2020",reg_no=reg,
            email=reg+"@example.com",dob="2000-01-01",employed="no",current_status="Studying"))
        return User.objects.get(username=reg.upper())
    def decide(self, u, **data):
        self.client.force_login(User.objects.get_or_create(username="boss", defaults={"is_staff":True})[0])
        self.client.post("/verification/", dict(id=u.verification.pk, **data))
        self.client.logout()
    def login(self, name, pw=PW, **k): return self.client.post("/", {"username":name,"password":pw}, **k)

    def test_alumni_approved(self):
        u = self.register("r1")
        self.assertContains(self.login("r1"), "awaiting Admin approval")
        self.decide(u, action="accept")
        url, data = link(), dict(username="meera", new_password1=PW, new_password2=PW)
        self.assertRedirects(self.client.post(url, data), "/")
        self.assertContains(self.client.get(url), "already used")
        self.assertRedirects(self.login("meera"), "/dashboard/")
        for path in ("/verification/", "/student/"): self.assertEqual(self.client.get(path).status_code, 302)
        self.assertEqual(self.client.get("/section/events/").status_code, 200)

    def test_rejected(self):
        u = self.register("r2")
        self.decide(u, action="reject", reason="  ")
        u.verification.refresh_from_db(); self.assertEqual(u.verification.status, "pending")
        self.decide(u, action="reject", reason="My own words 123")
        mail.outbox.clear()
        page = self.login("r2@example.com")
        self.assertNotContains(page, "My own words 123")
        self.assertEqual(mail.outbox[-1].to, ["r2@example.com"])
        self.assertContains(self.client.get(link(), follow=True), "My own words 123")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_student_and_admin(self):
        self.assertContains(self.login("S1"), "Incorrect username")
        self.assertEqual(self.client.get("/student/").status_code, 302)
        u = User.objects.create_user("S1", password=PW); StudentAccount.objects.create(user=u, reg_no="S1")
        self.assertRedirects(self.login("S1"), "/student/set-credentials/")
        self.assertRedirects(self.client.get("/student/"), "/student/set-credentials/")
        self.client.post("/student/set-credentials/", dict(username="anu", new_password1=PW+"x", new_password2=PW+"x"))
        self.assertEqual(self.client.get("/student/").status_code, 200)
        self.assertEqual(self.client.get("/section/careers/").status_code, 200)
        for path in ("/dashboard/", "/verification/"): self.assertEqual(self.client.get(path).status_code, 302)
        self.client.logout()
        User.objects.create_user("boss", password=PW, is_staff=True)
        self.assertRedirects(self.login("boss"), "/verification/")
