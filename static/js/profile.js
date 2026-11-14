/* =============================================================================
 * AI Citation
 * Description: Account-deletion confirmation modal logic. The destructive
 *              button stays disabled until the user types DELETE exactly.
 * Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06.
 * Prompt Summary: "Phase 2: delete-account modal that makes the user type
 *                  DELETE and disables the final button until it matches."
 * ========================================================================== */

(function () {
    "use strict";

    var modal = document.getElementById("deleteAccountModal");
    if (!modal) {
        return;
    }

    var input = modal.querySelector("[data-delete-confirm-input]");
    var submit = modal.querySelector("[data-delete-confirm-submit]");
    var expected = "DELETE";

    if (!input || !submit) {
        return;
    }

    var syncButtonState = function () {
        // 1. The comparison is intentionally exact: no trimming, no lowercase.
        submit.disabled = input.value !== expected;
    };

    input.addEventListener("input", syncButtonState);

    // 2. Bootstrap fires this after the modal is fully hidden. Resetting here
    //    prevents a half-typed confirmation from leaking into a later attempt.
    modal.addEventListener("hidden.bs.modal", function () {
        input.value = "";
        syncButtonState();
        input.focus();
    });

    // 3. Bootstrap moves focus into the modal on show; reset state first.
    modal.addEventListener("shown.bs.modal", function () {
        input.value = "";
        syncButtonState();
        input.focus();
    });

    syncButtonState();
})();
