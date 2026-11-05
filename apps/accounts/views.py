from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

# TODO - fill-in with actual business logic and redirect to views

@login_required
def profile_view(request):
    return HttpResponse("<h1>Placeholder: User Profile</h1>")

@login_required
def profile_edit(request):
    return HttpResponse("<h1>Placeholder: Edit Profile</h1>")

@login_required
def profile_delete(request):
    return HttpResponse("<h1>Placeholder: Delete Profile</h1>")