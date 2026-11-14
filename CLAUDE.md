# Project Context: UVA Books (CS 4750 Final Deliverable)

## 0. Project Reference Documents (Do Not Ignore)

These files are the authoritative specification, database schema, and design mockups for the entire project. You MUST consult these documents from disk (using the `@` references below) before making architectural decisions or implementing new phases.

- @docs/reference/proposal.pdf
- @docs/reference/milestone2.pdf
- @docs/reference/schema.sql

**Schema Precedence & Database Verification:**
- **Schema Precedence:** If there is a discrepancy between the Proposal PDF, the Milestone 2 PDF, and the SQL dump regarding the database schema (tables, columns, foreign keys, etc.), **`docs/reference/schema.sql` is the absolute source of truth.**
- **Querying the DB:** If you are ever unsure about the exact live database structure, you are permitted (and encouraged) to query the database directly using the locally running Cloud SQL Auth Proxy. You may use the `mysql` terminal client or Django's `manage.py shell` to run read-only commands (e.g., `DESCRIBE table;` or `SHOW TABLES;`) to verify the state.
- **CRITICAL - No Direct DB Modifications:** You must **NEVER** modify the database directly through the terminal (no `ALTER TABLE`, `CREATE TABLE`, `DROP`, or `UPDATE` schema commands). If a structural change is required, you must STOP, document the exact SQL in `revisions.md`, and ask for permission, as strictly outlined in the main Schema Immutability directives.

## Compaction Instructions
When compacting, always preserve:
- The full list of files created for Phase 7 (docs/manual_*.md and docs/report_assets.md).
- The strict rules: AI Citations, no inline JS/CSS, schema immutability, no manual DB modifications.
- The exact rubric requirements for the final report (advanced SQL, DB security, app security, concurrency, deployment steps).
- The project reference documents in @docs/reference/ (proposal.pdf, milestone2.pdf, schema.sql).

## 1. System Overview
- **Project:** UVA Books - A non-commercial, secondhand textbook marketplace for UVA students.
- **Tech Stack:** Django 5 (Python), MySQL hosted on Google Cloud Platform (GCP).
- **Roles:** `User` (buyers/sellers) and `Admin` (catalog managers/moderators).
- **Database State:** The MySQL DB is already initialized and pre-loaded on GCP. The legacy schema includes: `Address`, `User`, `Message`, `Author`, `Material`, `Book`, `Listing`, `Cart`, `Transaction`, `Department`, `CourseName`, `Course`, `CartListing`, `CourseMaterial`, `AuthorBook`. The approved post-Milestone-2 extension `CatalogRequest` is also present (see 1.1).
- **Advanced SQL:** The DB utilizes triggers (e.g., `trigger_after_delete_user`) and a stored procedure (`checkout_cart`). 

### 1.1 Approved Schema Extensions (applied 2026-11-07)
These decisions are contractual. The DDL execution record is in `revisions.md`; do not re-run it.

1. **`CatalogRequest` table:** Users can request a material/course that is missing from the catalog.
   - Model: `apps.catalog.models.CatalogRequest`, `managed = False`, `db_table = 'CatalogRequest'`.
   - The reviewer FK is mapped with `db_column='reviewed_by'` because the applied DDL column is `reviewed_by`, not Django's default `reviewed_by_id`.
   - Statuses: `Pending` (default), `Approved`, `Rejected`.
   - Requester submission: `/catalog/requests/new/` (`CatalogRequestCreateView`). `requester` always comes from the session.
   - Admin review: `/manage/catalog-requests/` and the dashboard widget. Approve/Reject set `status`, `reviewed_at`, and `reviewed_by`; only pending rows may be reviewed.
   - Never let a requester set or change the review fields from the browser.

2. **User soft delete:** `User.deleted_at` is a nullable DATETIME added to the legacy `User` table.
   - **Never call `user.delete()`** for account deletion. Set `deleted_at = timezone.now()` and `is_active = False`, then save `update_fields=['deleted_at', 'is_active']`.
   - This preserves listing, transaction and message foreign keys.
   - Django's `ModelBackend` rejects `is_active=False`; `CustomSocialAccountAdapter.pre_social_login` also rejects inactive or soft-deleted Google accounts.
   - Admin user management must show **Deleted** (`deleted_at` set) separately from **Suspended** (`is_active=False`, no `deleted_at`), and must not reactivate a deleted account.
   - `User.objects` intentionally returns all rows for administration. Public/marketplace queries must use `User.objects.active()` (excludes inactive + deleted) or `User.objects.deleted()` when auditing.

3. **CourseMaterial cascade:** `CourseMaterial_ibfk_1` now uses `ON DELETE CASCADE`.
   - Do **not** manually delete `CourseMaterial` rows in Python before deleting a `Course`; MySQL performs the cascade.
   - `trigger_after_delete_course` still removes an orphaned `CourseName`.
   - `CourseDeleteView` deliberately calls only `self.object.delete()`.

All legacy mappings remain `managed = False`; these schema extensions do not change that rule.

## 2. Core Directives & Output Rules

### Rule 1: Debugging Format
Whenever I ask for debugging help, you MUST use this exact numbered structure:
1. **Symptom:** What is the observable error/behavior?
2. **Likely Causes:** Ranked by probability based on the tech stack (Django/MySQL/GCP).
3. **Possible Solutions:** Step-by-step fixes for the causes.
4. **Tried Solutions:** (If I provide them, acknowledge why they failed).
5. **Verdict/Working Solution:** The most likely fix with the exact code changes.
6. **Future Caveats:** How to prevent this class of bug in the future (e.g., Django ORM best practices).

### Rule 2: Code Generation, Style & UI Consistency
- **Django/Pythonic Modularity:** Use Fat Models / Thin Views. Prefer Django ORM over raw SQL unless specifically integrating the Milestone 2 advanced SQL (use `cursor.callproc` for the stored procedure).
- **Comments:** Include solid, numbered comments explaining the *why* and *how*. Do NOT over-comment obvious syntax.
- **No Inline CSS/JS:** Absolutely no inline styles or `<script>` tags. All CSS goes in `static/css/`, all JS goes in `static/js/`.
- **AI Citation Header:** EVERY new Python, HTML, JS, and CSS file you generate MUST begin with the standard `AI Citation` comment block.
- **Testing:** After generating code for any app, run `python manage.py check` to verify there are no syntax or routing errors.
- **Template Architecture:**
  1. **Global Consistency:** All page templates MUST extend a central `base.html`. This base template must contain the shared navigation sidebar, global CSS/framework imports, and global footer.
  2. **Component Reusability:** Use `{% include %}` for repeated visual elements (e.g., listing cards, form fields).
  3. **Page Adaptability:** Use Django's `{% block content %}`, `{% block extra_css %}`, and `{% block extra_js %}` extensively. 

### Rule 3: Design System (Based on Figma Mockups)
Unless instructed otherwise, use **Bootstrap 5** (via CDN) and custom CSS to achieve the following visual system:
- **Color Palette:** Sidebar: Dark Navy Blue (`#1e293b`). Primary Buttons/Accents: Vibrant Orange (`#f97316`). Background: Very Light Gray (`#f8fafc`). Cards/Tables: White (`#ffffff`).
- **Layout:** Fixed left sidebar (approx 250px wide) with the "UVA Books" logo. Main content area occupies the remaining width.
- **UI Elements:** Status Badges: Pill-shaped (Green for "Available", Orange for "Pending", Red for "Cancelled"). Tables: Clean, striped headers, no vertical borders. Book covers: Fixed aspect ratios (`object-fit: cover`).

### Rule 4: CSS Architecture & DRY Principles
1. **Global CSS Variables (`:root`):** Never hardcode hex values. All design tokens MUST be defined exactly once in a single `static/css/variables.css`.
2. **No Redundant Aliases:** Do NOT create multiple variables for the same value. Pick one canonical name (e.g., `--color-primary`) and use it everywhere.
3. **Utility-First Approach:** Use Bootstrap 5 utility classes (e.g., `mt-3`, `d-flex`) before writing custom CSS for margins, padding, or flexbox.
4. **Safe CSS Refactoring:** When asked to reorganize CSS, preserve the exact visual output. Group related selectors together using BEM naming (`.listing-card__title`). Never change property values or specificity during a refactor.

### Rule 5: Handling Ambiguity
- If my prompt is vague, or if a requirement conflicts with standard DB practices, STOP. Explicitly state: "⚠️ **Ambiguity Alert:**" and explain the issue before providing code.

### Rule 6: Modals & JavaScript Modularity (Functionality First)
To prevent overlapping event listeners and broken UI flows, modals and their JS must be strictly isolated:
1. **No Inline JS:** Absolutely no inline JavaScript (e.g., `<button onclick="...">`). You must always consider reusable alternatives by attaching event listeners in separate, external JS files to maintain strict separation of concerns.
2. **Template Reusability:** Use a single, global HTML `<template>` or a Django `{% include %}` for the modal shell. Do NOT generate raw HTML modal strings inside JavaScript functions.
3. **Scoped Event Listeners:** Never attach global selectors for elements inside a modal. Use data attributes (e.g., `data-modal-action="submit"`) and scope the JS event listeners specifically to the modal's container.
4. **Clean State on Close:** Every modal's JS MUST include a cleanup function (e.g., Bootstrap's `hidden.bs.modal` event) to reset forms and destroy lingering listeners. This prevents stale data from a previous action.
5. **The Functionality Caveat (DRY Limit):** Do NOT over-abstract modals just to achieve DRY code. If Modal A (e.g., "Message Seller") and Modal B (e.g., "Delete Account") have fundamentally different workflows, keep their JS logic completely separate. **A working, slightly redundant component is vastly superior to a broken, overly-abstracted one.**

### Rule 7: Regressions and Best Practices
- Always consider the cascading effects of a change.
- Adhere strictly to the CS 4750 rubric: prioritize DB-level security and App-level security.

## 3. CS 4750 Rubric Specifics to Always Remember
- **No Manual DB Manipulation:** All CRUD must be done through Django views/forms.
- **Concurrency:** Ensure `transaction.atomic()` is used in Django views that interact with the `checkout_cart` logic.
- **Security:** Check `request.user.is_authenticated` and `request.user.is_admin` appropriately.