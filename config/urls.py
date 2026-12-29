from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth
from portal import views as v
from portal import admin_views as a
from portal import events as ev

urlpatterns = [
 path("django-admin/", admin.site.urls),
 path("", v.login_view, name="login"),
 path("student/set-credentials/", v.student_credentials, name="student_credentials"),
 path("student/", v.student_dashboard, name="student_dashboard"),
 path("register/", v.register, name="register"),
 path("logout/", auth.LogoutView.as_view(next_page="login"), name="logout"),
 path("verification/", v.verification, name="verification"),
 path("dashboard/", v.dashboard, name="dashboard"),
 path("alumni/<int:pk>/", v.profile, name="profile"),
 path("me/", v.edit_profile, name="edit_profile"),
 path("change-password/", v.change_password, name="change_password"),
 path("section/<slug:kind>/", v.section, name="section"),
 path("admin-home/", a.admin_home, name="admin_home"),
 path("upload-students/", a.upload_students, name="upload_students"),
 path("promote/", a.promote, name="promote"),
 path("events/", ev.alumni_events, name="alumni_events"),
 path("events/manage/", ev.admin_events, name="admin_events"),
 path("events/add/", ev.event_form, name="add_event"),
 path("events/<int:pk>/edit/", ev.event_form, name="edit_event"),
 path("events/<int:pk>/delete/", ev.delete_event, name="delete_event"),
 path("events/<int:pk>/participants/", ev.participants, name="participants"),
 path("events/<int:pk>/register/", ev.register_event, name="register_event"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
