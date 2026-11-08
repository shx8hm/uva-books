/* =============================================================================
 * AI Citation
 * Description: Messaging controller: auto-expanding textarea, 1000-char counter,
 *              whitespace validation, auto-scroll and AJAX message submission.
 *               Used by both the conversation page and listing Message Seller modal.
 * Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-08.
 * Prompt Summary: "Phase 5: isolated external chat.js for auto-expand, counter,
 *                  blank validation, AJAX send and graceful failures."
 * ========================================================================== */

(function () {
    "use strict";

    var MAX_LENGTH = 1000;
    var MAX_HEIGHT = 100;
    var WARNING_THRESHOLD = 50;

    function initChatForm(form) {
        var input = form.querySelector("[data-chat-input]");
        var submit = form.querySelector("[data-chat-submit]");
        var counter = form.querySelector("[data-chat-counter]");
        var errorBox = form.querySelector("[data-chat-error]");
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

        form.addEventListener("submit", function (event) {
            event.preventDefault();

            var content = input.value.trim();
            if (!content) {
                syncSubmitState();
                showError("Write a message before sending.");
                return;
            }

            hideError();
            submit.disabled = true;

            var csrfInput = form.querySelector(
                "[name=csrfmiddlewaretoken]"
            );

            fetch(form.action, {
                method: "POST",
                headers: {
                    "X-Requested-With": "XMLHttpRequest",
                    Accept: "application/json",
                    "X-CSRFToken": csrfInput ? csrfInput.value : ""
                },
                body: new FormData(form),
                credentials: "same-origin"
            })
                .then(function (response) {
                    return response
                        .json()
                        .catch(function () {
                            return {
                                ok: false,
                                error:
                                    "The server returned an unexpected response."
                            };
                        })
                        .then(function (payload) {
                            return { response: response, payload: payload };
                        });
                })
                .then(function (result) {
                    if (!result.response.ok || !result.payload.ok) {
                        throw new Error(
                            result.payload.error ||
                                "Message could not be sent."
                        );
                    }

                    var payload = result.payload;

                    // 2. The listing modal returns a conversation URL so the
                    //    first message goes straight into the inbox.
                    if (payload.redirect_url) {
                        window.location.assign(payload.redirect_url);
                        return;
                    }

                    // 3. The conversation endpoint returns rendered partial HTML.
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

    document.querySelectorAll("[data-chat-form]").forEach(initChatForm);
})();
