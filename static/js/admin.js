/* =============================================================================
 * AI Citation
 * Description: Shared confirmation-modal controller for the custom admin
 *              screens. It fills one reusable modal shell from data-* attributes
 *              and clears it on close so stale actions never linger.
 * Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06.
 * Prompt Summary: "Phase 6: admin moderation actions must confirm through a
 *                  reusable modal with scoped listeners and clean state."
 * ========================================================================== */

(function () {
    "use strict";

    var modalElement = document.getElementById("adminConfirmModal");
    if (!modalElement || !window.bootstrap || !window.bootstrap.Modal) {
        return;
    }

    var modal = window.bootstrap.Modal.getOrCreateInstance(modalElement);
    var form = modalElement.querySelector("[data-confirm-form]");
    var titleTarget = modalElement.querySelector("[data-confirm-title]");
    var textTarget = modalElement.querySelector("[data-confirm-text]");
    var submitButton = modalElement.querySelector("[data-confirm-submit]");

    if (!form || !titleTarget || !textTarget || !submitButton) {
        return;
    }

    // 1. Trigger buttons live outside the modal, so binding them here is safe.
    //    The listener is limited to the explicit data-admin-confirm opt-in.
    document.querySelectorAll("[data-admin-confirm]").forEach(function (trigger) {
        trigger.addEventListener("click", function (event) {
            event.preventDefault();

            var action = trigger.getAttribute("data-action");
            if (!action) {
                return;
            }

            form.setAttribute("action", action);
            titleTarget.textContent = trigger.getAttribute("data-title") || "Confirm action";
            textTarget.textContent = trigger.getAttribute("data-message") || "Are you sure you want to continue?";
            submitButton.textContent = trigger.getAttribute("data-confirm-label") || "Confirm";
            submitButton.className = "btn " + (trigger.getAttribute("data-confirm-class") || "btn-danger");

            modal.show();
        });
    });

    // 2. Block accidental submission if a trigger failed to provide an action.
    form.addEventListener("submit", function (event) {
        var action = form.getAttribute("action");
        if (!action || action === "#") {
            event.preventDefault();
        }
    });

    // 3. Clean state on close: no action, no text, no leftover button styling.
    modalElement.addEventListener("hidden.bs.modal", function () {
        form.setAttribute("action", "#");
        titleTarget.textContent = "";
        textTarget.textContent = "";
        submitButton.textContent = "";
        submitButton.className = "btn btn-danger";
    });
})();
