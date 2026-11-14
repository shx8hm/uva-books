/* =============================================================================
 * AI Citation
 * Description: Select2 initialization and required-field validation for the
 *              admin Material form's course multi-select.
 * Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-07.
 * Prompt Summary: "Make the CourseMaterial course selector searchable, required,
 *                  and visibly validated without inline JavaScript."
 * ========================================================================== */

(function () {
    "use strict";

    var select = document.getElementById("id_courses");
    if (!select || !select.form) {
        return;
    }

    var form = select.form;
    var errorBox = form.querySelector("[data-course-error]");
    var $ = window.jQuery;
    var hasSelect2 = !!($ && $.fn && $.fn.select2);

    function hasSelection() {
        // 1. Select2 updates the native select, so this works with or without
        //    the plugin (graceful degradation to a plain multiple select).
        return !!(select.selectedOptions && select.selectedOptions.length > 0);
    }

    function showError(visible) {
        if (!errorBox) {
            return;
        }

        if (visible) {
            if (!errorBox.textContent.trim()) {
                errorBox.textContent = "Select at least one course.";
            }
            errorBox.hidden = false;
        } else {
            errorBox.hidden = true;
        }
    }

    function markInvalid() {
        select.classList.add("is-invalid");
        select.setAttribute("aria-invalid", "true");
        showError(true);

        if (hasSelect2) {
            $(select)
                .next(".select2-container")
                .find(".select2-selection")
                .addClass("is-invalid");
        }
    }

    function clearInvalid() {
        select.classList.remove("is-invalid");
        select.removeAttribute("aria-invalid");
        showError(false);

        if (hasSelect2) {
            $(select)
                .next(".select2-container")
                .find(".select2-selection")
                .removeClass("is-invalid");
        }
    }

    if (hasSelect2) {
        // 2. closeOnSelect keeps the search open for multi-course selection.
        $(select).select2({
            theme: "bootstrap-5",
            width: "100%",
            placeholder: $(select).data("placeholder") || "Select at least one course",
            closeOnSelect: false,
            allowClear: true
        });

        $(select).on("change", function () {
            if (hasSelection()) {
                clearInvalid();
            }
        });
    }

    // 3. Native validation fires `invalid` on the hidden original select.
    //    Suppress the invisible native bubble and show our Bootstrap message.
    form.addEventListener(
        "invalid",
        function (event) {
            if (event.target !== select) {
                return;
            }
            event.preventDefault();
            markInvalid();
            if (hasSelect2) {
                $(select).select2("open");
            }
        },
        true
    );

    // 4. Fallback for browsers that do not dispatch invalid events for hidden
    //    controls. base.js has already run its submit spinner, so undo it when
    //    we cancel this submission.
    form.addEventListener("submit", function (event) {
        if (hasSelection()) {
            return;
        }

        event.preventDefault();
        markInvalid();
        if (hasSelect2) {
            $(select).select2("open");
        }

        var submit = form.querySelector('button[type="submit"]');
        if (submit) {
            var spinner = submit.querySelector(".spinner-border");
            if (spinner) {
                spinner.remove();
            }
            submit.disabled = false;
        }
    });

    // 5. Respect a server-rendered required error on first paint.
    if (errorBox && !errorBox.hidden) {
        markInvalid();
    } else if (hasSelection()) {
        clearInvalid();
    }
})();
