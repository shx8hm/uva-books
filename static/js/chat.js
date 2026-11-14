/* =============================================================================
 * AI Citation
 * Description: Messaging controller: auto-expanding textarea, 1000-char counter,
 *              whitespace validation, auto-scroll, AJAX send, sender-only edit
 *              mode and soft-delete DOM removal.
 *               Used by both the conversation page and listing Message Seller modal.
 * Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-08.
 * Prompt Summary: "Phase 5: isolated external chat.js for auto-expand, counter,
 *                  blank validation, AJAX send and graceful failures.
 *                  Phase 5.1: edit/save-edit and delete AJAX workflows."
 * ========================================================================== */

(function () {
    "use strict";

    var MAX_LENGTH = 1000;
    var MAX_HEIGHT = 100;
    var WARNING_THRESHOLD = 50;
    var toastTimer = null;

    function getChatForm() {
        return document.querySelector(".chat-input-area [data-chat-form]");
    }

    function getCsrfToken(form) {
        var input = form
            ? form.querySelector("[name=csrfmiddlewaretoken]")
            : null;
        if (input && input.value) {
            return input.value;
        }

        var match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[1]) : "";
    }

    function parseJsonResponse(response) {
        return response
            .json()
            .catch(function () {
                return {
                    ok: false,
                    error: "The server returned an unexpected response."
                };
            })
            .then(function (payload) {
                return { response: response, payload: payload };
            });
    }

    function requireSuccess(result, fallbackMessage) {
        if (!result.response.ok || !result.payload.ok) {
            throw new Error(result.payload.error || fallbackMessage);
        }
        return result.payload;
    }

    function showToast(message) {
        var toast = document.querySelector("[data-chat-toast]");
        if (!toast) {
            return;
        }
        toast.textContent = message;
        toast.hidden = false;
        window.clearTimeout(toastTimer);
        toastTimer = window.setTimeout(function () {
            toast.hidden = true;
        }, 5000);
    }

    function resetEditMode(form) {
        if (!form) {
            return;
        }

        delete form.dataset.editingMessageId;
        delete form.dataset.editUrl;

        var banner = form.querySelector("[data-chat-edit-banner]");
        if (banner) {
            banner.hidden = true;
        }

        var label = form.querySelector("[data-chat-submit-label]");
        if (label) {
            label.textContent = "Send";
        }

        var input = form.querySelector("[data-chat-input]");
        if (input) {
            input.value = "";
            input.style.height = "";
            input.dispatchEvent(new Event("input", { bubbles: true }));
        }
    }

    function enterEditMode(form, bubble, editButton) {
        var input = form.querySelector("[data-chat-input]");
        var text = bubble.querySelector(".chat-message__text");
        if (!input || !text) {
            return;
        }

        form.dataset.editingMessageId = bubble.dataset.messageId || "";
        form.dataset.editUrl = editButton.dataset.editUrl || "";

        input.value = text.textContent;
        input.dispatchEvent(new Event("input", { bubbles: true }));

        var banner = form.querySelector("[data-chat-edit-banner]");
        if (banner) {
            banner.hidden = false;
        }

        var label = form.querySelector("[data-chat-submit-label]");
        if (label) {
            label.textContent = "Save Edit";
        }

        input.focus();
        if (input.setSelectionRange) {
            input.setSelectionRange(input.value.length, input.value.length);
        }
        input.scrollIntoView({ block: "nearest" });
    }

    function initChatForm(form) {
        var input = form.querySelector("[data-chat-input]");
        var submit = form.querySelector("[data-chat-submit]");
        var counter = form.querySelector("[data-chat-counter]");
        var errorBox = form.querySelector("[data-chat-error]");
        var cancelEdit = form.querySelector("[data-chat-cancel-edit]");
        var history = document.querySelector("[data-chat-history]");
        var emptyState = document.querySelector("[data-chat-empty]");

        if (!input || !submit) {
            return;
        }

        function updateCounter() {
            var length = input.value.length;
            if (counter) {
                counter.textContent = length + " / " + MAX_LENGTH;
                counter.classList.toggle(
                    "chat-counter--warning",
                    MAX_LENGTH - length < WARNING_THRESHOLD
                );
            }
        }

        function autoExpand() {
            // 1. A hidden modal textarea has no layout; skip until it is shown.
            if (!input.offsetParent) {
                return;
            }
            input.style.height = "auto";
            input.style.height =
                Math.min(input.scrollHeight, MAX_HEIGHT) + "px";
        }

        function showError(message) {
            if (errorBox) {
                errorBox.textContent = message;
                errorBox.hidden = false;
            }
        }

        function hideError() {
            if (errorBox) {
                errorBox.textContent = "";
                errorBox.hidden = true;
            }
        }

        function syncSubmitState() {
            submit.disabled = input.value.trim().length === 0;
        }

        function updateAll() {
            updateCounter();
            autoExpand();
            syncSubmitState();
        }

        function scrollToBottom() {
            if (history) {
                history.scrollTop = history.scrollHeight;
            }
        }

        function clearInput() {
            input.value = "";
            input.style.height = "";
            updateAll();
        }

        input.addEventListener("input", function () {
            updateAll();
            hideError();
        });

        if (cancelEdit) {
            cancelEdit.addEventListener("click", function () {
                resetEditMode(form);
            });
        }

        form.addEventListener("submit", function (event) {
            event.preventDefault();

            var content = input.value.trim();
            if (!content) {
                syncSubmitState();
                showError("Write a message before sending.");
                return;
            }

            var editingId = form.dataset.editingMessageId;
            var requestUrl = editingId ? form.dataset.editUrl : form.action;
            if (!requestUrl) {
                showError("This message could not be saved.");
                syncSubmitState();
                return;
            }

            hideError();
            submit.disabled = true;

            fetch(requestUrl, {
                method: "POST",
                headers: {
                    "X-Requested-With": "XMLHttpRequest",
                    Accept: "application/json",
                    "X-CSRFToken": getCsrfToken(form)
                },
                body: new FormData(form),
                credentials: "same-origin"
            })
                .then(parseJsonResponse)
                .then(function (result) {
                    return requireSuccess(
                        result,
                        editingId
                            ? "Message could not be saved."
                            : "Message could not be sent."
                    );
                })
                .then(function (payload) {
                    // 2. Editing updates the existing row and leaves the thread
                    //    in place; no page reload and no duplicate bubble.
                    if (editingId) {
                        var bubble = history
                            ? history.querySelector(
                                  '[data-message-id="' + editingId + '"]'
                              )
                            : null;
                        if (bubble) {
                            var text = bubble.querySelector(
                                ".chat-message__text"
                            );
                            if (text) {
                                text.textContent = payload.content;
                            }
                        }
                        resetEditMode(form);
                        return;
                    }

                    // 3. The listing modal returns a conversation URL so the
                    //    first message goes straight into the inbox.
                    if (payload.redirect_url) {
                        window.location.assign(payload.redirect_url);
                        return;
                    }

                    // 4. The conversation endpoint returns rendered partial HTML.
                    if (payload.html && history) {
                        if (emptyState) {
                            emptyState.hidden = true;
                        }
                        history.insertAdjacentHTML("beforeend", payload.html);
                        scrollToBottom();
                    }

                    clearInput();
                    submit.disabled = true;
                })
                .catch(function (error) {
                    showError(
                        error && error.message
                            ? error.message
                            : "Message could not be sent. Check your connection and try again."
                    );
                    syncSubmitState();
                });
        });

        updateAll();
        scrollToBottom();
    }

    function initMessageActions() {
        var history = document.querySelector("[data-chat-history]");
        if (!history) {
            return;
        }

        // 5. Delegated listeners stay scoped to the history pane, so messages
        //    inserted by the AJAX send response get actions automatically.
        history.addEventListener("click", function (event) {
            var editButton = event.target.closest("[data-chat-edit]");
            if (editButton) {
                event.preventDefault();
                var editBubble = editButton.closest(".chat-message");
                var editForm = getChatForm();
                if (!editBubble) {
                    return;
                }
                if (!editForm) {
                    showToast("Editing is unavailable in this conversation.");
                    return;
                }
                enterEditMode(editForm, editBubble, editButton);
                return;
            }

            var deleteButton = event.target.closest("[data-chat-delete]");
            if (!deleteButton) {
                return;
            }

            event.preventDefault();
            var bubble = deleteButton.closest(".chat-message");
            if (!bubble) {
                return;
            }
            if (
                !window.confirm(
                    "Delete this message? This cannot be undone."
                )
            ) {
                return;
            }

            var form = getChatForm();
            if (
                form &&
                form.dataset.editingMessageId === bubble.dataset.messageId
            ) {
                resetEditMode(form);
            }

            deleteButton.disabled = true;
            fetch(deleteButton.dataset.deleteUrl, {
                method: "POST",
                headers: {
                    "X-Requested-With": "XMLHttpRequest",
                    Accept: "application/json",
                    "X-CSRFToken": getCsrfToken(form)
                },
                credentials: "same-origin"
            })
                .then(parseJsonResponse)
                .then(function (result) {
                    return requireSuccess(
                        result,
                        "Message could not be deleted."
                    );
                })
                .then(function () {
                    // 6. Fade the row out before removing it from the DOM.
                    bubble.classList.add("chat-message--removing");
                    window.setTimeout(function () {
                        bubble.remove();
                    }, 220);
                })
                .catch(function (error) {
                    deleteButton.disabled = false;
                    showToast(
                        error && error.message
                            ? error.message
                            : "Message could not be deleted. Try again."
                    );
                });
        });
    }

    document.querySelectorAll("[data-chat-form]").forEach(initChatForm);
    initMessageActions();
})();
