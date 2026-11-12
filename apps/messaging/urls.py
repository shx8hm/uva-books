# =============================================================================
# AI Citation
# Description: Messaging routes: inbox, per-partner conversation, AJAX send and
#              sender-only message edit/soft-delete endpoints.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-08.
# Prompt Summary: "Phase 5: wire /inbox/, /inbox/<user_id>/ and the AJAX
#                  /inbox/<user_id>/send/ endpoint. Phase 5.1: add
#                  /messages/edit/<id>/ and /messages/delete/<id>/."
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

    # AJAX sender-only message actions. Both return JSON and never reload.
    path('messages/edit/<int:message_id>/', views.edit_message, name='edit_message'),
    path(
        'messages/delete/<int:message_id>/',
        views.delete_message,
        name='delete_message',
    ),

    # Conversation Page (with a specific user)
    # Proposal Page 3, Section 5b
    path('inbox/<int:user_id>/', views.inbox, name='conversation'),
]
