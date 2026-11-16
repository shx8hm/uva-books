<!--
AI Citation
Description: DevOps and debugging manual for the UVA Books messaging app,
             covering the split-pane inbox, Max/GroupBy conversation summaries,
             AJAX send/edit/delete, session-based unread state, and the listing
             Message Seller integration.
Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-15.
Prompt Summary: "Phase 7: document messaging models/views/forms/templates/chat.js,
                  AJAX chat and soft-delete workflows, debugging checklists, and
                  the complete file inventory, including known schema limitations."
-->

# Messaging — DevOps & Debugging Manual

## 1. Scope

The messaging app implements one-to-one buyer/seller chat. It owns:

- the Discord-like split-pane Inbox at `/messaging/inbox/`;
- the active conversation at `/messaging/inbox/<user_id>/`;
- JSON Ajax endpoints for sending, editing, and soft-deleting messages;
- the session-based unread marker used because the legacy `Message` table has no
  read-state column;
- the listing-detail **Message Seller** handoff into the inbox.

The app maps the legacy `Message` table with `managed = False`. It does not add a
read column, listing FK, attachment column, or any other schema field. The
database has a `chk_no_self_message` CHECK constraint (`sender_id <> receiver_id`).

## 2. Architecture Overview

### 2.1 Data model

`apps/messaging/models.py` defines `Message`:

| Field | Mapping | Notes |
|---|---|---|
| `message_id` | AutoField PK | Legacy primary key |
| `timestamp` | DateTimeField | No updated-at/edited-at column |
| `sender` | FK to `accounts.User` | `related_name="sent_messages"` |
| `receiver` | FK to `accounts.User` | `related_name="received_messages"` |
| `content` | TextField | Product length limit 1,000 characters |
| `is_deleted` | BooleanField | Soft-delete flag; messages are never hard-deleted |

Two different FKs to `User` require explicit reverse accessor names; without
them Django would generate conflicting `message_set` names. `is_deleted` is a
MySQL TINYINT represented as a Python boolean. There is no read flag and no
foreign key to `Listing`, so those product features are implemented with
session state and UI context only.

### 2.2 Views and URL map

| URL | View | Auth | Purpose |
|---|---|---|---|
| `/messaging/inbox/` | `inbox` | `@login_required` | Conversation list / empty active pane |
| `/messaging/inbox/<user_id>/` | `inbox` | `@login_required` | Active conversation |
| `/messaging/inbox/<user_id>/send/` | `send_message` | Login + POST | AJAX create; normal POST fallback |
| `/messaging/messages/edit/<message_id>/` | `edit_message` | Login + POST | Sender-only edit; JSON |
| `/messaging/messages/delete/<message_id>/` | `delete_message` | Login + POST | Sender-only soft delete; JSON |

The app is mounted under `/messaging/` in `config/urls.py`; the app-local routes
are `inbox/...` and `messages/...`. The seller Orders Received **Message Buyer**
link and the listing modal's success response use the `messaging:conversation`
URL name rather than hard-coded paths.

### 2.3 Conversation-summary query

`_partner_expression(user)` uses a `Case/When` expression:

- for rows sent by the current user, the partner is `receiver_id`;
- otherwise the partner is `sender_id`.

`_conversation_summaries` then filters non-deleted rows involving the user,
annotates `partner_id`, groups by that annotation, and takes
`Max("timestamp")` to get one latest row per partner. For timestamp ties, it
re-queries the partner's rows at that timestamp and chooses the highest
`message_id`, matching chronological ordering in the thread.

### 2.4 Unread state without a schema change

`Message` has no read flag. The current browser session stores
`messaging_last_seen`, a dictionary mapping partner ID strings to the highest
message ID the user has seen. A received latest message with a greater ID is
marked unread and receives bold snippet styling and a dot; opening the thread
updates the session marker to the last non-deleted message ID.

This is intentionally browser-session scoped:

- it disappears when cookies/session are cleared;
- it is not shared across browsers/devices;
- it does not survive session expiry;
- it is not a substitute for a durable read-receipt model.

### 2.5 Templates, CSS, and JavaScript

- `templates/messaging/inbox.html` is the split-pane page. It contains the
  conversation sidebar, active header, history, edit banner, input form, and
  action toast. It has no inline `<script>` tags.
- `_conversation_item.html` renders one left-pane partner row.
- `_message_bubble.html` renders one flat avatar-left message row and
  sender-only edit/delete buttons.
- `static/js/chat.js` is the shared external controller. It initializes every
  `[data-chat-form]` (the conversation form and the listing modal), auto-expands
  the textarea, enforces the counter/blank rules, posts CSRF-protected AJAX,
  appends rendered message HTML, handles edit mode, deletes with a fade, and
  shows error toasts. It is loaded once from `base.html`.
- Chat layout and message-action styles live in `static/css/styles.css`; design
  tokens live in `static/css/variables.css`.

## 3. Key Workflows

### 3.1 Load the Inbox and find the latest message per conversation

1. `/messaging/inbox/` requires authentication.
2. `_conversation_summaries` runs the grouped `Max(timestamp)` query over
   non-deleted messages involving the user.
3. It bulk-loads partner `User` rows with `User.objects.in_bulk`.
4. For each partner it fetches the latest row at that timestamp, resolving ties
   by highest `message_id`.
5. It compares the latest received ID to `session["messaging_last_seen"]` to
   decide unread emphasis.
6. The template renders one conversation row per partner, newest first.
7. If the user opens a `user_id`, the view also filters a chronological message
   list for that pair, excluding `is_deleted=True`.

### 3.2 Open a conversation and mark it read

1. `/messaging/inbox/<user_id>/` checks for self-messaging and redirects with an
   error.
2. It loads the partner and the pair's non-deleted messages, ordered by
   `timestamp, message_id`.
3. If the partner is inactive or soft-deleted, `partner_can_receive=False`; the
   history remains visible but the input is replaced by a read-only warning.
4. If messages exist, the view writes the highest message ID into the session
   `messaging_last_seen` dictionary for that partner.
5. The active partner is inserted at the top of the conversation list if the pair
   has no messages yet, so a new thread can be started immediately.
6. The history is rendered; `chat.js` scrolls it to the bottom.

### 3.3 Send a message through AJAX

1. `chat.js` intercepts the form submit, trims content, checks the 1,000-char
   limit and blank validation, disables the button, and posts
   `FormData` to the form action.
2. The request includes `X-Requested-With: XMLHttpRequest`,
   `Accept: application/json`, and `X-CSRFToken`.
3. `send_message` validates:
   - the target is not the sender;
   - the target is active and not soft-deleted;
   - `MessageForm` accepts non-blank, <=1,000-character content.
4. On success it creates the `Message` with `timestamp=timezone.now()` and
   `is_deleted=False`.
5. In AJAX mode it renders `_message_bubble.html` with both the message and the
   current user, so the new row has its sender-only action buttons. It returns
   `{ok, html, message_id, timestamp}`.
6. `chat.js` hides the empty state, inserts the HTML, scrolls to the bottom, and
   clears/collapses the input. It never reloads the page.
7. A normal POST falls back to a redirect to the conversation and a Django
   message.
8. The listing modal uses the same controller. Its endpoint returns a
   `redirect_url` for the seller conversation; `chat.js` navigates there so the
   first message opens the Inbox.

### 3.4 Edit a message

1. Only sender-owned bubbles render the edit button (`message.sender_id ==
   user.pk`).
2. `chat.js` puts the message text into the main input, shows the edit banner,
   changes the submit label to **Save Edit**, stores the message ID and edit URL
   on the form, and focuses the textarea.
3. Submit goes to `/messaging/messages/edit/<id>/` with `MessageForm`
   validation. The endpoint returns JSON `{ok, message_id, content}`.
4. `chat.js` updates `.chat-message__text` with `textContent` (safe), resets the
   edit banner/input, and restores **Send**.
5. The server rejects non-senders with 403 and missing/deleted messages with 404.
   A validation failure is JSON 400 and remains visible in the form error box.

### 3.5 Delete a message

1. Only the sender sees the trash button. On click, `chat.js` asks for a
   `window.confirm`; cancelling does nothing.
2. The POST goes to `/messaging/messages/delete/<id>/` with CSRF.
3. The view sets `message.is_deleted = True` and calls
   `save(update_fields=["is_deleted"])`. It never calls `message.delete()`.
4. On success, `chat.js` adds the fade class, removes the row after ~220ms, and
   refreshes the edit state if that same message was being edited.
5. Unauthorized requests return 403 JSON; missing/already-deleted requests return
   404. Failures show a visible toast without reloading.
6. All conversation queries exclude `is_deleted=True`, so deleted content
   disappears from both the thread and latest-message summary after reload.

### 3.6 Listing detail and Orders Received integration

1. The listing detail template includes `_message_seller_modal.html` for an
   authenticated buyer who is neither owner nor admin.
2. The modal form posts to `marketplace:listing_message` and carries the shared
   chat data attributes. It shows the listing summary, counter, inline error, and
   Send button.
3. `listing_message` uses the shared `MessageForm`, blocks self/inactive
   sellers, creates the `Message`, and returns a conversation redirect URL for
   AJAX; a normal POST falls back to the listing detail with a flash message.
4. The seller Orders Received **Message Buyer** link calls
   `messaging:conversation` with `order.transaction.buyer_id`, opening a normal
   conversation even if no prior messages exist.

## 4. Debugging Checklist

### 4.1 AJAX send returns 400 or nothing happens

1. **Symptom:** The Send button spinner/disabled state ends, but no message
   appears; the inline error shows a validation or server error.
2. **Causes:** Blank/whitespace content; content > 1,000 characters; self
   target; inactive target; missing CSRF token; expired session.
3. **Fix:** Check `MessageForm` errors and the JSON `error`; confirm the form
   includes `{% csrf_token %}` and `chat.js` sends `X-CSRFToken`. Verify
   `chk_no_self_message` is not being triggered by a self-target.

### 4.2 AJAX returns 403

1. **Symptom:** Browser console shows forbidden; the toast reports an error.
2. **Causes:** CSRF token missing/expired; the user is logged out; a reverse
   proxy strips headers; `CSRF_COOKIE_SECURE` on an HTTP local connection.
3. **Fix:** Use HTTPS in production, keep the CSRF cookie, and ensure
   `chat.js` gets the token from the form or `csrftoken` cookie. Reload the
   session if it expired.

### 4.3 The conversation list shows duplicate or missing partners

1. **Symptom:** One partner appears twice, or a thread disappears.
2. **Causes:** The partner `Case/When` expression was changed; a message has
   `is_deleted=True`; the user has no non-deleted messages with that partner;
   timestamp tie handling was altered.
3. **Fix:** Preserve the annotation/GROUP BY pattern and the
   `is_deleted=False` filters. The latest-at-timestamp requery intentionally
   chooses the highest message ID.

### 4.4 Unread bold never clears

1. **Symptom:** The conversation remains bold after opening it.
2. **Causes:** No messages exist, so the view does not write a `last_seen`
   marker; the session was not saved; another browser/session has its own
   marker.
3. **Fix:** This is session-based by design. Open a thread with at least one
   message, ensure `SESSION_SAVE_EVERY_REQUEST`/session persistence is normal,
   and remember that a different browser has an independent unread state. A
   durable fix would require an approved read-state schema change.

### 4.5 Message edit/delete returns 404

1. **Symptom:** The action fails and the toast reports “Message not found.”
2. **Causes:** The message was already soft-deleted; a stale page still has the
   button; the ID belongs to another conversation.
3. **Fix:** Reload the conversation. Deleted messages are intentionally not
   editable or deletable again.

### 4.6 Message edit/delete returns 403

1. **Symptom:** The toast reports “You can only edit/delete your own messages.”
2. **Cause:** The endpoint enforces `sender_id == request.user.pk`; the button
   should only appear on own messages.
3. **Fix:** Confirm `_message_bubble.html` checks
   `message.sender_id == user.pk`; do not rely only on hiding the button. The
   server check is authoritative.

### 4.7 The listing modal textarea does not auto-expand or counter

1. **Symptom:** The modal counter stays at zero or the textarea stays small.
2. **Causes:** `chat.js` was not loaded; the form lacks `data-chat-form`; the
   textarea lacks `data-chat-input`; the modal is hidden at page load and the
   auto-expand guard skipped until an input event.
3. **Fix:** Confirm the global base script loads `chat.js`, the modal form has
   the data attributes, and the user types after opening the modal. The hidden
   modal guard is deliberate; it avoids measuring a zero-layout element.

### 4.8 Deleted messages still appear

1. **Symptom:** A deleted row remains visible.
2. **Causes:** The row was removed from the DOM in another tab but not in this
   one; a view query is missing `is_deleted=False`; the reload is stale.
3. **Fix:** Refresh. Verify both `_conversation_summaries` and the active
   conversation query filter `is_deleted=False`. Never hard-delete message rows.

### 4.9 No messages show even though the database has rows

1. **Symptom:** The Inbox is empty.
2. **Causes:** The logged-in user is not the sender/receiver; all rows for that
   pair are soft-deleted; the query's partner annotation is wrong; the selected
   database is not `uvabook`; the local Cloud SQL Proxy is down.
3. **Fix:** Query `Message.objects.filter(Q(sender=user)|Q(receiver=user),
   is_deleted=False)` in `manage.py shell`; confirm the proxy and DB env. Check
   `is_deleted` values before assuming a UI bug.

### 4.10 Inline JavaScript/static errors after deployment

1. **Symptom:** No chat behavior, 404 for `chat.js`, or console errors.
2. **Causes:** `collectstatic` was not run; WhiteNoise is not serving `/static/`;
   a page was modified to use inline script; the global base script was removed.
3. **Fix:** Confirm `WhiteNoiseMiddleware` in `base.py`, run
   `collectstatic --noinput --settings=config.settings.prod`, and keep
   `chat.js` as an external file loaded from `base.html`. Never add inline
   scripts or event-handler attributes.

## 5. File Inventory

### 5.1 Application source

| File | Purpose |
|---|---|
| `apps/messaging/__init__.py` | Package marker |
| `apps/messaging/apps.py` | `MessagingConfig` registration |
| `apps/messaging/models.py` | Unmanaged `Message` mapping |
| `apps/messaging/forms.py` | Shared `MessageForm` (non-blank, 1,000-char limit) |
| `apps/messaging/views.py` | Inbox, conversation, send, edit, delete, summaries |
| `apps/messaging/urls.py` | Inbox/conversation/send/edit/delete routes |

### 5.2 Templates and frontend

| File | Purpose |
|---|---|
| `templates/messaging/inbox.html` | Split-pane chat page and edit/toast UI |
| `templates/messaging/_conversation_item.html` | Left-pane partner row and unread state |
| `templates/messaging/_message_bubble.html` | Message row and sender-only actions |
| `static/js/chat.js` | Shared AJAX send/edit/delete/auto-expand/counter controller |
| `static/css/variables.css` | Design tokens |
| `static/css/styles.css` | `.chat-layout`, `.chat-sidebar`, message actions, edit banner, toast |
| `templates/components/_avatar.html` | Sender/partner avatar |
| `templates/components/_empty_state.html` | Empty conversation/selection states |
| `templates/components/_status_badge.html` | Inactive partner badge |
| `templates/base.html` | Loads Bootstrap, base.js, and global chat.js |
| `templates/includes/user_sidebar.html` | Messages navigation and active state |

### 5.3 Cross-app integration

| File | Purpose |
|---|---|
| `templates/marketplace/_message_seller_modal.html` | Message Seller modal using chat.js |
| `apps/marketplace/views.py::listing_message` | Creates the first message and returns conversation redirect |
| `templates/marketplace/_seller_sale_row.html` | Message Buyer link to the conversation |
| `apps/accounts/models.py::User` | Sender/receiver FK target; active/deleted checks |
| `apps/common/presentation.py` | Shared material labels if the modal summary is extended |

## 6. Known Limitations and Documentation Notes

1. **No durable read state.** `Message` has no read column. Unread is
   session-based; clearing cookies resets it. A persistent read receipt would
   require an approved schema change, which is out of scope.
2. **No listing/order foreign key on `Message`.** The listing modal's summary is
   UI context only; the database record is a user-to-user message. The buyer link
   from Orders Received likewise opens a general conversation.
3. **No attachments or images.** `Message.content` is TEXT; the UI is text-only.
4. **No “edited” marker.** `Message` has no updated-at column; editing changes
   only `content`. The timestamp remains the original send time.
5. **Left-pane snippet can be stale after edit/delete until reload.** The
   conversation history updates immediately, but the conversation-summary
   sidebar is rendered server-side. This is a UX limitation, not a data
   integrity issue.
6. **No visible pagination/history virtualization.** Long threads render the
   full non-deleted history. This is acceptable for the project dataset and is
   not changed in this documentation-only phase.
