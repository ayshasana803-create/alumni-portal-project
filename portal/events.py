from django import forms
from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Event, EventRegistration
from .views import allow, role

class EventForm(forms.ModelForm):
    mode = forms.ChoiceField(label="Event Type", choices=[("", "Select type")] + Event.MODES)
    audience = forms.ChoiceField(label="Target Audience", choices=[("", "Select audience")] + Event.AUDIENCES)
    time = forms.TimeField(label="Start Time", input_formats=["%I:%M %p", "%I:%M%p", "%I %p", "%H:%M"],
        widget=forms.TimeInput(format="%I:%M %p", attrs={"placeholder": "10:30 AM"}),
        error_messages={"invalid": "Enter the time like 10:30 AM."})
    end_time = forms.TimeField(label="End Time", input_formats=["%I:%M %p", "%I:%M%p", "%I %p", "%H:%M"],
        widget=forms.TimeInput(format="%I:%M %p", attrs={"placeholder": "12:00 PM"}),
        error_messages={"invalid": "Enter the time like 12:00 PM."})

    class Meta:
        model = Event
        fields = ["title","date","time","end_time","mode","url","location","photo","host","host_photo","audience","description"]
        widgets = {"date": forms.DateInput(attrs={"type":"date"})}

    def clean(self):
        d = super().clean()
        start, end = d.get("time"), d.get("end_time")
        if start and end and end <= start:
            self.add_error("end_time", "The end time must be after the start time.")
        mode = d.get("mode")
        if mode == "online":
            d["location"] = ""
            if not d.get("url") and "url" not in self.errors: self.add_error("url", "Enter the meeting URL.")
        elif mode == "offline":
            d["url"] = ""
            if not d.get("location"): self.add_error("location", "Enter the venue.")
        return d

@allow("admin")
def admin_events(request):
    return render(request, "portal/admin_events.html", {"events": Event.objects.all()})

@allow("admin")
def event_form(request, pk=None):
    event = get_object_or_404(Event, pk=pk) if pk else None
    form = EventForm(request.POST or None, request.FILES or None, instance=event)
    if form.is_valid():
        form.save()
        messages.success(request, "Event saved.")
        return redirect("admin_events")
    return render(request, "portal/event_form.html", {"form": form, "editing": bool(pk)})

@require_POST
@allow("admin")
def delete_event(request, pk):
    get_object_or_404(Event, pk=pk).delete()
    messages.success(request, "Event deleted.")
    return redirect("admin_events")

@allow("admin")
def participants(request, pk):
    event = get_object_or_404(Event, pk=pk)
    rows = []
    for r in event.registrations.select_related("user"):
        person = getattr(r.user, "profile", None) or getattr(r.user, "student", None)
        rows.append({"name": getattr(person, "name", "") or r.user.username, "email": r.user.email, "when": r.created})
    return render(request, "portal/participants.html", {"event": event, "rows": rows})

@require_POST
@allow("alumni", "student")
def register_event(request, pk):
    event = get_object_or_404(Event, pk=pk, audience__in=[role(request.user), "both"])
    if event.date < timezone.localdate(): raise Http404
    _, created = EventRegistration.objects.get_or_create(event=event, user=request.user)
    return JsonResponse({"message": "Registration successful!" if created else "You are already registered.",
                         "url": event.url, "location": event.location})

@allow("alumni")
def alumni_events(request):
    return render(request, "portal/alumni_events.html", {"events": Event.visible_to(request.user, "alumni")})