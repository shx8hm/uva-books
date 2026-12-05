<!--
AI Citation
Description: DevOps and debugging manual for the UVA Books catalog app, covering
             unmanaged course/material models, search, course detail, CSV export,
             and the user CatalogRequest workflow.
Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-15.
Prompt Summary: "Phase 7: document catalog model relationships, search/pagination,
                  course detail, CatalogRequest and CSV workflows, debugging
                  checklists, and the complete file inventory."
-->

# Catalog — DevOps & Debugging Manual

## 1. Scope

The catalog app exposes the read-only UVA course catalog and the user-facing
request workflow. It maps the legacy `Material`, `Book`, `Author`, `AuthorBook`,
`Department`, `CourseName`, `Course`, and `CourseMaterial` tables, plus the
approved `CatalogRequest` extension. It does not create or modify any SQL table.

Catalog pages are public, except the CatalogRequest submission page, which
requires authentication. Administrators manage the same catalog rows through
`apps/adminpanel/`; that workflow is documented in `manual_admin.md`.

## 2. Architecture Overview

### 2.1 Data model

The models in `apps/catalog/models.py` are all `managed = False`. Their database
tables and relationships are:

1. **`Material`** — the parent entity referenced by listings and course links.
   `type` is `Book`, `Technology`, or `Other`.
2. **`Book`** — a one-to-one child of `Material` (`material_id` is both the FK and
   primary key). It stores title, edition, 13-character ISBN, and publication
   year. `Book.year_published` is protected by the
   `trg_book_year_insert`/`trg_book_year_update` triggers (no future years).
3. **`Author`** — author identity; **`AuthorBook`** is a composite-PK join table
   between `Author` and `Book`.
4. **`Department`** — department name and abbreviation (`CS`, etc.).
5. **`CourseName`** — the normalized title/description/credits lookup. Its
   primary key is the `course_name` string, not an integer.
6. **`Course`** — department + number + `CourseName` FK. The unique key is
   `(department_id, course_number)`.
7. **`CourseMaterial`** — composite-PK join table between `Course` and
   `Material`. It is the required “which courses need this material?” relation.
   The applied DDL gives `CourseMaterial_ibfk_1` `ON DELETE CASCADE`; deleting a
   course removes its links in MySQL.
8. **`CatalogRequest`** — the approved 2026-11-07 extension. It stores a
   requester, title, optional 13-digit ISBN, optional note, status
   (`Pending`, `Approved`, `Rejected`), created time, and reviewer fields. The
   reviewer FK is mapped with `db_column='reviewed_by'`; using Django's default
   `reviewed_by_id` would break against the applied table.

### 2.2 Query/service layer

`apps/catalog/views.py` has two shared helpers:

1. `_course_search_params(request)` normalizes `q` and `dept` from `GET`.
2. `_filtered_courses(request)` builds one queryset for both the HTML page and
   the CSV export:
   - `Course.objects.select_related("department", "course_name")`;
   - title search with `icontains`;
   - numeric course-number search only when the query is all digits;
   - department filter only when `dept` is numeric;
   - ordering by department abbreviation then course number.

Sharing this helper guarantees that a CSV download contains exactly the rows the
user sees after filtering.

### 2.3 Views and URLs

| URL | View | Authentication | Purpose |
|---|---|---|---|
| `/catalog/courses/` | `CourseListView` | Public | Search/filter/paginated course table |
| `/catalog/courses/export/` | `course_list_csv` | Public | Filtered CSV attachment |
| `/catalog/courses/<int:course_id>/` | `course_detail` | Public | Materials/listings detail |
| `/catalog/materials/` | `material_list` | Public | Placeholder only |
| `/catalog/requests/new/` | `CatalogRequestCreateView` | `LoginRequiredMixin` | Submit and track a request |

`/catalog/courses/export/` is declared before the numeric detail route so
`export` is never parsed as a course ID.

### 2.4 Template and presentation layer

- `templates/catalog/course_list.html` uses the shared filter-bar pattern,
  responsive table, pagination include, CSV action, and empty state.
- `templates/catalog/course_detail.html` uses Bootstrap tabs for
  **Required Materials** and **Available Listings**. The same template serves
  students and admins; only the heading, back link, action links, and empty-state
  buttons switch on `request.user.is_admin`.
- `templates/catalog/request_form.html` renders the request form and the user's
  ten most recent requests with status badges.
- `templates/catalog/_course_row.html`, `_material_item.html`, and
  `_listing_row.html` are the reusable row/item partials.
- Shared presentation helpers in `apps/common/presentation.py` supply condition
  tones and material labels. The course detail view queries `Listing` from the
  marketplace app but does not modify it.

## 3. Key Workflows

### 3.1 Course search, department filter, and pagination

1. The user submits `q` and/or `dept` from the filter bar.
2. `CourseListView.get_queryset()` calls `_filtered_courses`.
3. Text search applies `course_name__course_name__icontains`; if `q` is digits,
   it also applies an exact numeric `course_number` match.
4. The department filter applies only for a numeric department ID.
5. Results are ordered by department abbreviation and course number.
6. `ListView` paginates at `COURSES_PER_PAGE = 20`; the shared
   `components/_pagination.html` preserves the active query string.
7. If no rows match, the template renders a friendly empty state and a reset
   link rather than an empty table.

### 3.2 Filtered CSV export

1. The **Download CSV** link appends `{% querystring %}` so `q` and `dept` are
   carried to `/catalog/courses/export/`.
2. `course_list_csv` calls the same `_filtered_courses` helper.
3. It creates a `text/csv; charset=utf-8` response with an attachment filename
   containing the local date, writes a UTF-8 BOM (`﻿`), and then emits the
   header `Department, Course Number, Course Title, Credits, Description`.
4. `courses.iterator()` streams rows; no page-local limit is applied, so the
   export represents the full filtered set.
5. The BOM is deliberate: it keeps Excel from misreading accented course text.

### 3.3 Course detail and available listings

1. `course_detail` fetches the course with `select_related` for department and
   course name, then fetches required materials through
   `CourseMaterial`.
2. It fetches `Listing` rows where the listing’s material is linked to the
   course, `quantity > 0`, and the seller is active with no `deleted_at`.
3. Listings are ordered by price and newest date; each receives a presentation
   condition tone.
4. There is no `Listing.status` column. Availability is derived from quantity,
   active seller state, and pending/transaction relationships elsewhere; the
   course page itself shows only listings with quantity > 0.
5. Admin context:
   - `admin_material_add_url` is generated as
     `/manage/materials/create/?course_id=<course_id>`.
   - The template displays **Manage Courses**, **Manage Course: ...**, and
     **Add Material to Course (Admin)** only when `request.user.is_admin`.
   - Admin empty states link to the material form or the admin listing list.
   - Student/anonymous empty states link to Request a Material.
6. The course ID query parameter is consumed by
   `MaterialCreateView.get_initial()` to pre-select the current course.

### 3.4 CatalogRequest submission and tracking

1. The signed-in user opens `/catalog/requests/new/`.
2. `CatalogRequestForm` accepts `title`, optional `isbn`, and `note`. It strips
   text, requires an ISBN to be exactly 13 digits when present, and leaves the
   review fields out entirely.
3. `form_valid` sets `form.instance.requester = self.request.user` from the
   session. It never trusts a posted requester.
4. `status` starts as the database/model default `Pending`; `reviewed_at` and
   `reviewed_by` remain blank.
5. The view re-renders the same page and adds the user's ten most recent requests
   (newest first) to the context, so the user can track status immediately.
6. Approval/rejection happens only through the adminpanel endpoints documented
   in `manual_admin.md`; only pending requests may be reviewed.

### 3.5 Cross-app admin operations affecting catalog rows

1. Material → Course synchronization is handled in
   `apps/adminpanel/views.py::_sync_material_courses`. It removes unchecked
   `CourseMaterial` links and creates missing links inside a transaction. The
   admin Material form requires at least one course.
2. Course deletion calls `self.object.delete()` only. MySQL's cascade removes
   `CourseMaterial`; `trigger_after_delete_course` removes an orphaned
   `CourseName`.
3. Material deletion is blocked by existing listings because
   `Listing_ibfk_2` is `NO ACTION`; this is referential integrity, not a bug.

## 4. Debugging Checklist

### 4.1 CSV route returns a 404 or tries to parse “export” as a course ID

1. **Symptom:** `/catalog/courses/export/` 404s, or the detail view receives
   `course_id="export"` and fails.
2. **Cause:** URL order was changed so `<int:course_id>` precedes `export`.
3. **Fix:** Keep `path("courses/export/", ...)` before
   `path("courses/<int:course_id>/", ...)` in `apps/catalog/urls.py`.

### 4.2 CSV opens with garbled characters in Excel

1. **Symptom:** Accented titles or department text display incorrectly.
2. **Cause:** Missing BOM or a non-UTF-8 response.
3. **Fix:** Confirm `content_type="text/csv; charset=utf-8"` and
   `response.write("\ufeff")` before the header row. Do not write a literal
   invisible BOM into the Python source.

### 4.3 Course detail shows no required materials

1. **Symptom:** A course has materials in the admin, but the student tab is
   empty.
2. **Likely causes:** No `CourseMaterial` links; a link points to a different
   course; the query path is wrong.
3. **Fix:** Query `CourseMaterial.objects.filter(course=<course>)`; confirm the
   admin Material form saved the selected courses. Remember that
   `CourseMaterial` is a manual join table, not a ManyToManyField.

### 4.4 Admin course deletion fails

1. **Symptom:** Delete returns an error message instead of deleting.
2. **Likely causes:** The applied cascade was not installed; another FK still
   references the course; the request was not POST.
3. **Fix:** Verify `CourseMaterial_ibfk_1` has `ON DELETE CASCADE` in
   `information_schema.REFERENTIAL_CONSTRAINTS`. Do not manually delete links in
   Python. Check the `CourseDeleteView` message and server log.

### 4.5 `CatalogRequest` raises `OperationalError: Unknown column reviewed_by_id`

1. **Symptom:** Admin catalog-request list or dashboard 500s.
2. **Cause:** The model FK was mapped without `db_column='reviewed_by'`.
3. **Fix:** Keep `db_column='reviewed_by'` on
   `CatalogRequest.reviewed_by`. The approved DDL column is not Django's
   default `reviewed_by_id`.

### 4.6 `CatalogRequest` review fields can be changed by a requester

1. **Symptom:** A user-submitted request shows an unexpected reviewer/status.
2. **Cause:** A form or view exposes fields outside `title`, `isbn`, `note`, or
   trusts posted requester/review fields.
3. **Fix:** Keep `CatalogRequestForm.Meta.fields` limited to the three user
   fields; set `requester` from `request.user`; restrict approve/reject to
   `admin_required` POST actions and pending rows.

### 4.7 `material_list` returns placeholder HTML

1. **Symptom:** `/catalog/materials/` displays “Placeholder: Material List”.
2. **Cause:** This is the current implementation:
   `material_list` returns `HttpResponse("<h1>Placeholder: Material List</h1>")`.
3. **Status:** Known missing feature. It is documented here and deliberately not
   changed in this documentation-only phase. The main material management UI is
   `/manage/materials/`.

### 4.8 Search returns unexpected results for a numeric query

1. **Symptom:** Searching “4750” returns courses whose names contain “4750” but
   not the exact number, or vice versa.
2. **Cause:** `_filtered_courses` ORs title search with numeric course-number
   search.
3. **Fix:** Treat this as intended behavior; use the department filter or click
   the matching course. If exact-number-only behavior is desired, that is a
   product change requiring a code review, not a database change.

### 4.9 CourseName rename is unavailable

1. **Symptom:** The course name field is disabled while editing.
2. **Cause:** `CourseNameForm.__init__` disables the primary-key field after
   creation; a rename would cascade through `Course.course_name`.
3. **Fix:** This is intentional. Create a new CourseName and reassign courses;
   do not force a PK rename.

### 4.10 Book year/lookup errors

1. **Symptom:** Creating/editing a Book fails with a future-year error.
2. **Cause:** The database trigger rejects negative or future years.
3. **Fix:** Correct the year in the admin Material form; the form also validates
   `max_value=date.today().year`. The database remains the final authority.

## 5. File Inventory

### 5.1 Application source

| File | Purpose |
|---|---|
| `apps/catalog/__init__.py` | Package marker |
| `apps/catalog/apps.py` | `CatalogConfig` registration |
| `apps/catalog/models.py` | Material, Book, Author, AuthorBook, Department, CourseName, Course, CourseMaterial, CatalogRequest |
| `apps/catalog/forms.py` | `CatalogRequestForm` with ISBN/title/note validation |
| `apps/catalog/views.py` | Course search/list, CSV, course detail, material placeholder, CatalogRequest create |
| `apps/catalog/urls.py` | Catalog routes described above |

### 5.2 Templates

| File | Purpose |
|---|---|
| `templates/catalog/course_list.html` | Searchable/paginated course table + CSV + reset |
| `templates/catalog/course_detail.html` | Course header, tabs, materials, listings, admin/student contexts |
| `templates/catalog/request_form.html` | CatalogRequest form and requester status table |
| `templates/catalog/_course_row.html` | One course table row + view action |
| `templates/catalog/_material_item.html` | One required-material list item |
| `templates/catalog/_listing_row.html` | One available listing table row |
| `templates/components/_course_badges.html` | Course code badges for a material |
| `templates/components/_material_label.html` | Book title or non-book material label |
| `templates/components/_pagination.html` | Bootstrap pagination preserving filters |
| `templates/components/_empty_state.html` | Friendly zero-result state |
| `templates/components/_form_field.html`, `_form_errors.html` | Form rendering/validation |

### 5.3 Shared/static/config touchpoints

| File | Purpose |
|---|---|
| `static/css/variables.css`, `static/css/styles.css` | Catalog tables, tabs, filter bar, pagination |
| `apps/common/presentation.py` | Condition tones/material labels/course labels |
| `apps/marketplace/models.py` | Listing rows shown on course detail |
| `apps/adminpanel/views.py` | Admin catalog CRUD, CourseMaterial sync, CatalogRequest review |
| `templates/base.html` | Global shell/sidebar |
| `config/urls.py` | Mounts `/catalog/` |
| `revisions.md` | Applied CatalogRequest/CourseMaterial DDL record |
| `docs/reference/schema.sql` | Authoritative legacy schema |

## 6. Known Limitations and Documentation Notes

1. `/catalog/materials/` is a placeholder view, not a searchable material page.
2. Course detail has no pagination for materials/listings; it is a single
   course view and the expected dataset is small.
3. There is no `Listing.status` column and no catalog-level image column. Course
   detail lists only `quantity > 0` listings from active sellers.
4. `CatalogRequest` approval does not automatically create a `Material`/`Book`;
   an administrator must add the catalog row through the Material admin form.
   This is a deliberate control, not a database operation.
5. All catalog tables are unmanaged. Do not use `makemigrations` or
   `ALTER TABLE` to change them; use the approved SQL revision process.
