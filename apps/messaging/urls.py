# =============================================================================
# AI Citation
# Description: Messaging routes: inbox, per-partner conversation and AJAX send.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-08.
# Prompt Summary: "Phase 5: wire /inbox/, /inbox/<user_id>/ and the AJAX
#                  /inbox/<user_id>/send/ endpoint."
# =============================================================================

from django.urls import path

from . import views

app_name = 'messaging'

urlpatterns = [
    # Inbox (Discord-like standalone messaging page)
    # Proposal Page 3, Section 5a
    path('inbox/', views.inbox, name='inbox'),

    # AJAX/fallback message creation for a partner conversation.
    path('inbox/<int:user_id>/send/', views.send_message, name='send_message'),

    # Conversation Page (with a specific user)
    # Proposal Page 3, Section 5b
    path('inbox/<int:user_id>/', views.inbox, name='conversation'),
]
