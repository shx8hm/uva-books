# =============================================================================
# AI Citation
# Description: Messaging views: split-pane inbox/conversation and AJAX message
#              sending, editing and soft deletion. Conversation summaries use a
#              Case/GroupBy Max query; unread bolding is session-based because
#              Message has no read flag.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-08.
# Prompt Summary: "Phase 5: build the Discord-like inbox, chronological thread,
#                  Max/GroupBy latest-message list and AJAX send endpoints.
#                  Phase 5.1: sender-only AJAX edit and is_deleted soft delete."
# =============================================================================

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Case, F, IntegerField, Max, Q, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import User

from .forms import MessageForm
from .models import Message


def _partner_expression(user):
    """1. In a user's message row, the other participant's id.

    Sent messages use receiver_id; received messages use sender_id. This makes
    one GROUP BY produce one row per conversation partner.
    """
    return Case(
        When(sender=user, then=F("receiver_id")),
        default=F("sender_id"),
        output_field=IntegerField(),
    )


def _conversation_summaries(user, session):
    """2. Latest message per partner using Max + GROUP BY.

    Message has no read column. To avoid a schema change, the current browser
    session records the highest message id seen per partner. A received latest
    message with a larger id is considered unread and is bolded in the left pane.
    """
    partner_expression = _partner_expression(user)

    latest_rows = list(
        Message.objects.filter(
            Q(sender=user) | Q(receiver=user),
            is_deleted=False,
        )
        .annotate(partner_id=partner_expression)
        .values("partner_id")
        .annotate(latest_at=Max("timestamp"))
        .order_by("-latest_at")
    )

    partner_ids = [row["partner_id"] for row in latest_rows]
    partners = User.objects.in_bulk(partner_ids)
    last_seen = session.get("messaging_last_seen", {})
    summaries = []

    for row in latest_rows:
        partner = partners.get(row["partner_id"])
        if partner is None:
            continue

        # 2.1 Timestamp ties are resolved by the highest message id, matching
        #     the chronological ordering used in the conversation pane.
        latest = (
            Message.objects.filter(
                Q(sender=user, receiver=partner)
                | Q(sender=partner, receiver=user),
                is_deleted=False,
                timestamp=row["latest_at"],
            )
            .select_related("sender")
            .order_by("-message_id")
            .first()
        )
        if latest is None:
            continue

        last_seen_id = int(last_seen.get(str(partner.pk), 0) or 0)
        summaries.append(
            {
                "partner": partner,
                "latest": latest,
                "is_unread": (
                    latest.sender_id != user.pk
                    and latest.pk > last_seen_id
                ),
            }
        )

    return summaries


@login_required
def inbox(request, user_id=None):
    """3. Conversation list on the left and the active thread on the right."""
    user = request.user
    active_partner = None
    chat_messages = []
    partner_can_receive = False

    if user_id is not None:
        if user_id == user.pk:
            messages.error(request, "You cannot message yourself.")
            return redirect("messaging:inbox")

        active_partner = get_object_or_404(User, pk=user_id)
        chat_messages = list(
            Message.objects.filter(
                Q(sender=user, receiver=active_partner)
                | Q(sender=active_partner, receiver=user),
                is_deleted=False,
            )
            .select_related("sender")
            .order_by("timestamp", "message_id")
        )
        partner_can_receive = (
            active_partner.is_active and active_partner.deleted_at is None
        )

        # 3.1 Opening a thread marks it read in this session. The current
        #     session has no read column to update in MySQL.
        if chat_messages:
            last_seen = request.session.get("messaging_last_seen", {})
            last_seen[str(active_partner.pk)] = int(chat_messages[-1].pk)
            request.session["messaging_last_seen"] = last_seen

    conversations = _conversation_summaries(user, request.session)

    # 3.2 A new thread reached from a listing or Orders Received may not have
    #     any messages yet, so add the active partner to the left pane.
    if active_partner and not any(
        conversation["partner"].pk == active_partner.pk
        for conversation in conversations
    ):
        conversations.insert(
            0,
            {
                "partner": active_partner,
                "latest": None,
                "is_unread": False,
            },
        )

    return render(
        request,
        "messaging/inbox.html",
        {
            "conversations": conversations,
            "active_partner": active_partner,
            "chat_messages": chat_messages,
            "partner_can_receive": partner_can_receive,
        },
    )


@login_required
@require_POST
def send_message(request, user_id):
    """4. Create a message and return JSON for AJAX or redirect as a fallback."""
    partner = get_object_or_404(User, pk=user_id)
    is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"
    error = None

    if partner.pk == request.user.pk:
        error = "You cannot message yourself."
    elif not partner.is_active or partner.deleted_at is not None:
        error = "This user is no longer active."
    else:
        form = MessageForm(request.POST)
        if form.is_valid():
            message = Message.objects.create(
                sender=request.user,
                receiver=partner,
                content=form.cleaned_data["content"],
                timestamp=timezone.now(),
                is_deleted=False,
            )

            if is_ajax:
                html = render_to_string(
                    "messaging/_message_bubble.html",
                    {"message": message, "user": request.user},
                    request=request,
                )
                return JsonResponse(
                    {
                        "ok": True,
                        "html": html,
                        "message_id": message.pk,
                        "timestamp": message.timestamp.isoformat(),
                    }
                )

            messages.success(request, "Message sent.")
            return redirect("messaging:conversation", user_id=partner.pk)

        errors = form.errors.get("content")
        error = errors[0] if errors else "Write a message before sending."

    if is_ajax:
        return JsonResponse({"ok": False, "error": error}, status=400)

    messages.error(request, error)
    return redirect("messaging:conversation", user_id=partner.pk)


def _message_action_error(message, status):
    """5. Keep edit/delete failures JSON-shaped for the fetch() controller."""
    return JsonResponse({"ok": False, "error": message}, status=status)


@login_required
@require_POST
def edit_message(request, message_id):
    """6. Sender-only AJAX edit. Deleted messages are never editable.

    Message.content is a TEXT column; product validation lives in MessageForm
    so the 1,000-character and non-blank rules match the send endpoint.
    """
    message = Message.objects.filter(pk=message_id, is_deleted=False).first()
    if message is None:
        return _message_action_error("Message not found.", 404)
    if message.sender_id != request.user.pk:
        return _message_action_error(
            "You can only edit your own messages.", 403
        )

    form = MessageForm(request.POST)
    if not form.is_valid():
        errors = form.errors.get("content")
        return _message_action_error(
            errors[0] if errors else "Write a message before saving.",
            400,
        )

    message.content = form.cleaned_data["content"]
    message.save(update_fields=["content"])
    return JsonResponse(
        {
            "ok": True,
            "message_id": message.pk,
            "content": message.content,
        }
    )


@login_required
@require_POST
def delete_message(request, message_id):
    """7. Sender-only soft delete via is_deleted; never call message.delete()."""
    message = Message.objects.filter(pk=message_id, is_deleted=False).first()
    if message is None:
        return _message_action_error("Message not found.", 404)
    if message.sender_id != request.user.pk:
        return _message_action_error(
            "You can only delete your own messages.", 403
        )

    message.is_deleted = True
    message.save(update_fields=["is_deleted"])
    return JsonResponse({"ok": True, "message_id": message.pk})
