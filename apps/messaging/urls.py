from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    # Inbox (Discord-like standalone messaging page)
    # Proposal Page 3, Section 5a
    path('inbox/', views.inbox, name='inbox'),
    
    # Conversation Page (with a specific user)
    # Proposal Page 3, Section 5b
    path('inbox/<int:user_id>/', views.conversation, name='conversation'),
]