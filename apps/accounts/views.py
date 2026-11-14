# =============================================================================
# AI Citation
# Description: Account settings views: view profile, edit profile + address, and
#              soft-delete the signed-in user's account (User.deleted_at).
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06;
#                  updated 2026-11-07 for the approved soft-delete schema.
# Prompt Summary: "Phase 2 + soft-delete follow-up: /profile/, /profile/edit/,
#                  /profile/delete/; deletion deactivates the user and stamps
#                  deleted_at instead of calling user.delete()."
# =============================================================================

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AddressForm, DeleteAccountForm, ProfileForm
from .models import Address


@login_required
def profile_view(request):
    """1. Read-only account overview plus the delete-account entry point."""
    # 1.1 The address is a FK with on_delete=PROTECT; accessing it here keeps
    #     the template free of lazy query surprises.
    address = request.user.address
    return render(
        request,
        "accounts/profile.html",
        {"address": address},
    )


@login_required
def profile_edit(request):
    """2. Edit personal fields and the linked Address in one POST."""
    user = request.user
    current_address = user.address

    if request.method == "POST":
        user_form = ProfileForm(request.POST, instance=user)
        address_form = AddressForm(request.POST, instance=current_address)

        if user_form.is_valid() and address_form.is_valid():
            try:
                with transaction.atomic():
                    # 2.1 OAuth sign-ups share one placeholder Address row. If
                    #     another user still references it, never mutate the
                    #     shared row: create (or reuse) an identical, private
                    #     address instead. This prevents cross-account edits.
                    if current_address.users.exclude(pk=user.pk).exists():
                        new_address, _ = Address.objects.get_or_create(
                            address_line_1=address_form.cleaned_data["address_line_1"],
                            address_line_2=address_form.cleaned_data["address_line_2"],
                            city=address_form.cleaned_data["city"],
                            state=address_form.cleaned_data["state"],
                            zip=address_form.cleaned_data["zip"],
                            country=address_form.cleaned_data["country"],
                        )
                        user.address = new_address
                    else:
                        address_form.save()

                    user_form.save()
            except IntegrityError:
                messages.error(
                    request,
                    "That address could not be saved because it conflicts with another record. "
                    "Adjust the address and try again.",
                )
            else:
                messages.success(request, "Your profile was updated.")
                return redirect("accounts:profile")
    else:
        user_form = ProfileForm(instance=user)
        address_form = AddressForm(instance=current_address)

    return render(
        request,
        "accounts/profile_edit.html",
        {
            "user_form": user_form,
            "address_form": address_form,
            "account": user,
            "address": current_address,
        },
    )


@login_required
@require_POST
def profile_delete(request):
    """3. Soft-delete the signed-in user.

    The approved schema adds `User.deleted_at`. We never call user.delete():
    the row must survive so listings, transactions and messages keep valid
    foreign keys. Setting `is_active=False` makes Django's ModelBackend reject
    future logins; the Google adapter also checks `deleted_at`.
    """
    form = DeleteAccountForm(request.POST)
    if not form.is_valid():
        errors = form.errors.get("confirm", [])
        messages.error(
            request,
            errors[0] if errors else "Type DELETE exactly to confirm account deletion.",
        )
        return redirect("accounts:profile")

    user = request.user

    # 3.1 A single UPDATE: both the audit marker and the native auth gate.
    #     The MySQL trigger_after_update_user runs, but the address is unchanged,
    #     so no address row is removed.
    user.deleted_at = timezone.now()
    user.is_active = False
    user.save(update_fields=["deleted_at", "is_active"])

    # 3.2 logout() flushes the session; flash the success message afterwards so
    #     it is written to the new session and survives the redirect.
    logout(request)
    messages.success(request, "Your account has been deleted.")
    return redirect("marketplace:home")
