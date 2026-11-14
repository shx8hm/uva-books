# =============================================================================
# AI Citation
# Description: Account settings routes mounted at the project root.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06.
# Prompt Summary: "Phase 2: expose /profile/, /profile/edit/ and /profile/delete/ for the accounts app."
# =============================================================================

from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    # View/Edit/Delete Account (Proposal Page 3, Section 1a)
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_edit, name='profile_edit'),
    path('profile/delete/', views.profile_delete, name='profile_delete'),
]
