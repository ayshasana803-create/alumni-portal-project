from django.contrib import admin
from . import models as m
for model in (m.Profile, m.Employment, m.Activity, m.Response): admin.site.register(model)
