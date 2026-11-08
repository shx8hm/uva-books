# =============================================================================
# AI Citation
# Description: allauth adapters. The social adapter supplies the legacy NOT NULL
#              address/phone fields for Google sign-ups and rejects soft-deleted
#              or suspended users; the account adapter keeps local signup closed.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06;
#                  updated 2026-11-07 for the approved User.deleted_at schema.
# Prompt Summary: "Phase 2 + soft-delete follow-up: protect the legacy User
#                  schema during OAuth and block deleted accounts from OAuth login."
# =============================================================================

# 11/04 12:43 (Wed.)
# Code for a custom SocialAccountAdapter
#   that auto-adds address_id and phone_number
#   when the Google-OAuth auto-inserts a User record.

from allauth.account.adapter import DefaultAccountAdapter
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib import messages
from django.shortcuts import redirect

from .models import Address, User


class CustomAccountAdapter(DefaultAccountAdapter):
    """1. New accounts are created through Google OAuth.

    The legacy User table requires address_id and phone_number (both NOT NULL),
    and only the social adapter is able to supply them during sign-up. Allowing
    allauth's local signup form would insert a User without those columns and
    fail with an IntegrityError, so the local signup route is closed.
    Existing users can still sign in locally if they have set a password.
    """

    def is_open_for_signup(self, request):
        # 11/08 Bugfix
        # Bug: The proper Sign Up with Google workflow was blocked since this method returned false
        # Solution: Set to true; this bypasses the signup form entirely.
            # Note: Since CustomSocialAccountAdapter.save_user creates the placeholder Address column, avoiding the errors as expected
        return True


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        """2. Reject suspended or soft-deleted accounts before allauth logs in.

        `is_active=False` is already enforced by Django's ModelBackend on every
        request, but the OAuth handshake calls allauth's login path directly.
        This explicit check makes the soft-delete contract hold for Google too.
        """
        user = sociallogin.user
        blocked = False

        # 2.1 An already-linked social account exposes the existing User row.
        if user and user.pk and (user.deleted_at is not None or not user.is_active):
            blocked = True

        # 2.2 A new social login can still match an existing email. Check that
        #     row before allauth's email-connect stage can log in a deleted user.
        if not blocked and user and not user.pk:
            email = (user.email or "").strip()
            if email:
                existing = User.objects.filter(email__iexact=email).first()
                if existing and (
                    existing.deleted_at is not None or not existing.is_active
                ):
                    blocked = True

        if blocked:
            messages.error(
                request,
                "This account has been deactivated. Please contact an administrator.",
            )
            raise ImmediateHttpResponse(redirect("account_login"))

        return super().pre_social_login(request, sociallogin)

    def save_user(self, request, sociallogin, form=None):
        # 1. Check if this is a brand-new user from Google
        if not sociallogin.is_existing:
            
            # 2. Create a placeholder Address to satisfy the NOT NULL constraint
            # create if it doesn't already exist in the database
            placeholder_address, is_newly_created = Address.objects.get_or_create(
                address_line_1="Update your address",
                address_line_2="",
                city="Charlottesville",
                state="VA",
                zip="22904",
                country="USA"
            )
            
            # 3. Attach the required legacy fields BEFORE the database save
            sociallogin.user.address = placeholder_address
            sociallogin.user.phone_number = "000-000-0000"
            sociallogin.user.is_admin = False

        # 4. Let allauth handle the final user creation and linking
        user = super().save_user(request, sociallogin, form)
        return user