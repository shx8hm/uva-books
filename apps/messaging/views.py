from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

# TODO - replace placeholders

@login_required
def inbox(request):
    return HttpResponse("<h1>Placeholder: Inbox</h1>")

@login_required
def conversation(request, user_id):
    return HttpResponse(f"<h1>Placeholder: Conversation with User {user_id}</h1>")