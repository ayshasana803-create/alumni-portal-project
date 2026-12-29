from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("portal", "0002_profile_login_name"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.RenameField("verification", "reason", "rejection_reason"),
        migrations.AlterField("verification", "rejection_reason", models.TextField(blank=True, null=True)),
        migrations.AddField("verification", "activated_at", models.DateTimeField(blank=True, null=True)),
        migrations.CreateModel("StudentAccount", [
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("reg_no", models.CharField(max_length=30, unique=True)),
            ("is_first_login", models.BooleanField(default=True)),
            ("user", models.OneToOneField(on_delete=models.CASCADE, related_name="student", to=settings.AUTH_USER_MODEL))]),
    ]
