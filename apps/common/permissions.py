# =============================================================================
# AI Citation
# Description: Application-level authorization helpers for standard users and
#              the custom /manage/ administration views.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06.
# Prompt Summary: "Enforce @login_required and request.user.is_admin checks so
#                  Users cannot reach Admin views and vice versa."
# =============================================================================

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect


def is_admin_user(user):
    """1. Return True only for authenticated administrators.

    `is_admin` is the legacy MySQL TINYINT flag used by the project. Django
    superusers are also allowed so a freshly created superuser can bootstrap
    the custom admin screens without a manual SQL update.
    """
    return bool(
        user.is_authenticated
        and (getattr(user, "is_admin", False) or user.is_superuser)
    )


def admin_required(view_func):
    """2. Function-view guard: login first, then the admin flag."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not is_admin_user(request.user):
            messages.error(request, "Administrator access is required for that page.")
            return redirect("marketplace:home")
        return view_func(request, *args, **kwargs)

    return _wrapped


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """3. Class-based-view guard with the same rules as `admin_required`.

    Anonymous users are redirected to the allauth login page by
    LoginRequiredMixin; authenticated non-admins get a message and are sent
    back to the storefront instead of seeing a bare 403 page.
    """

    def test_func(self):
        return is_admin_user(self.request.user)

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, "Administrator access is required for that page.")
            return redirect("marketplace:home")
        return super().handle_no_permission()
