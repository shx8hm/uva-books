/* =============================================================================
 * AI Citation
 * Description: Select2 initialization for the listing form's material search.
 * Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-08.
 * Prompt Summary: "Phase 4: make the 100+ material dropdown searchable without
 *                  inline JavaScript."
 * ========================================================================== */

(function () {
    "use strict";

    var materialSelect = document.getElementById("id_material");
    if (!materialSelect) {
        return;
    }

    var $ = window.jQuery;
    if (!$ || !$.fn || !$.fn.select2) {
        // Graceful degradation: the native select remains usable if the CDN
        // assets fail to load.
        return;
    }

    $(materialSelect).select2({
        theme: "bootstrap-5",
        width: "100%",
        placeholder:
            $(materialSelect).data("placeholder") ||
            "Search for a book or material",
        allowClear: true
    });
})();
