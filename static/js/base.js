/* =============================================================================
 * AI Citation
 * Description: Global, page-agnostic behaviour: responsive sidebar toggle and
 *              the opt-in submit-spinner used by forms with data-loading.
 * Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06.
 * Prompt Summary: "Phase 1: make the fixed desktop sidebar collapsible on
 *                  mobile without inline JavaScript, and add loading feedback
 *                  for form submissions."
 * ========================================================================== */

(function () {
    "use strict";

    // 1. Responsive sidebar. The same toggle controls the desktop-to-mobile
    //    drawer, so state is driven by one class on #appSidebar.
    var sidebar = document.getElementById("appSidebar");
    var backdrop = document.getElementById("sidebarBackdrop");
    var toggles = document.querySelectorAll("[data-sidebar-toggle]");
    var desktopQuery = window.matchMedia("(min-width: 992px)");

    if (sidebar && toggles.length) {
        var setOpen = function (isOpen) {
            sidebar.classList.toggle("is-open", isOpen);
            document.body.classList.toggle("sidebar-open", isOpen);
            toggles.forEach(function (toggle) {
                toggle.setAttribute("aria-expanded", String(isOpen));
            });
            if (backdrop) {
                backdrop.hidden = !isOpen;
            }
        };

        toggles.forEach(function (toggle) {
            toggle.addEventListener("click", function () {
                setOpen(!sidebar.classList.contains("is-open"));
            });
        });

        if (backdrop) {
            backdrop.addEventListener("click", function () {
                setOpen(false);
            });
        }

        // 2. Escape closes the drawer for keyboard users.
        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape" && sidebar.classList.contains("is-open")) {
                setOpen(false);
            }
        });

        // 3. Never leave the page scroll-locked after rotating/resizing.
        desktopQuery.addEventListener("change", function (event) {
            if (event.matches) {
                setOpen(false);
            }
        });

        // 4. Navigating on mobile should dismiss the drawer.
        sidebar.querySelectorAll(".sidebar-link").forEach(function (link) {
            link.addEventListener("click", function () {
                if (!desktopQuery.matches) {
                    setOpen(false);
                }
            });
        });
    }

    // 5. Forms opt in with data-loading to prevent accidental double submits.
    //    The server remains the source of truth for validation errors.
    document.querySelectorAll("form[data-loading]").forEach(function (form) {
        form.addEventListener("submit", function () {
            var submit = form.querySelector('button[type="submit"], input[type="submit"]');
            if (!submit || submit.disabled) {
                return;
            }
            if (submit.tagName === "BUTTON") {
                var spinner = document.createElement("span");
                spinner.className = "spinner-border spinner-border-sm me-2";
                spinner.setAttribute("role", "status");
                spinner.setAttribute("aria-hidden", "true");
                submit.prepend(spinner);
                submit.disabled = true;
            }
        });
    });
})();
