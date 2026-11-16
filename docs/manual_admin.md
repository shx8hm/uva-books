<!--
AI Citation
Description: DevOps and debugging manual for the custom UVA Books /manage/
             administration app, covering permission gates, catalog CRUD,
             required CourseMaterial synchronization, CatalogRequest review,
             user soft-delete/suspension, and marketplace moderation.
Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-15.
Prompt Summary: "Phase 7: document the custom admin app's views, forms, templates,
                  admin.js modal workflow, permission checks, catalog/user/
                  marketplace moderation, debugging checklists, and file inventory."
-->

# Administration — DevOps & Debugging Manual

## 1. Scope

`apps.adminpanel` is a custom administration application mounted at `/manage/`.
It is deliberately separate from Django's `/admin/` site and owns no database
models. It operates on the unmanaged models owned by `accounts`, `catalog`,
`marketplace`, and `messaging`.

The admin area covers:

- dashboard statistics and pending catalog requests;
- Course, Department, CourseName, and Material CRUD;
- required Material-to-Course links (`CourseMaterial`);
- CatalogRequest approval/rejection;
- user suspension and soft deletion;
- listing and transaction moderation;
- message soft-delete/restore.

The DB remains immutable. No admin form creates a column/table; it writes only
existing legacy columns or the approved CatalogRequest/deleted_at extensions.

## 2. Architecture Overview

### 2.1 Permission layer

`apps/common/permissions.py` defines the single source of truth:

1. `is_admin_user(user)` returns true only when authenticated and either the
   legacy `is_admin` flag is truthy or `is_superuser` is true.
2. `admin_required` is the function-view decorator. It wraps
   `@login_required`, then checks the flag. A standard user receives an error
   message and is redirected to the marketplace home.
3. `AdminRequiredMixin` is the class-based-view equivalent
   (`LoginRequiredMixin` + `UserPassesTestMixin`). Anonymous users go to the
   allauth login page; authenticated non-admins get the same message/redirect.

`templates/base.html` chooses the admin sidebar when
`user.is_admin or user.is_superuser`; ordinary users never receive the admin
navigation. This is a presentation convenience only; every `/manage/` view is
also server-protected.

### 2.2 URL map

All routes are under `/manage/`:

| Area | Routes |
|---|---|
| Dashboard | `/manage/` |
| Courses | `/manage/courses/`, `create/`, `<pk>/edit/`, `<pk>/delete/` |
| Departments | `/manage/courses/departments/`, `create/`, `<pk>/edit/`, `<pk>/delete/` |
| Course names | `/manage/courses/names/`, `create/`, `<str:pk>/edit/`, `<str:pk>/delete/` |
| Materials | `/manage/materials/`, `create/`, `<pk>/edit/`, `<pk>/delete/` |
| Catalog requests | `/manage/catalog-requests/`, `<pk>/approve/`, `<pk>/reject/` |
| Users | `/manage/users/`, `<pk>/toggle-active/`, `<pk>/delete/` |
| Listings | `/manage/listings/`, `<pk>/delete/` |
| Transactions | `/manage/transactions/`, `<pk>/cancel/`, `<pk>/delete/` |
| Messages | `/manage/messages/`, `<pk>/toggle-removed/` |

### 2.3 View architecture

`apps/adminpanel/views.py` contains:

1. **`dashboard`** — counts users, active listings, transactions, visible
   messages; pending transaction count; recent listings/users; pending
   CatalogRequests.
2. **`AdminFormContextMixin`** — common form title/subtitle/cancel target.
3. **`AdminDeleteView`** — POST-only shared delete behavior. It calls
   `self.object.delete()` and catches `IntegrityError`, showing a friendly
   blocked-delete message rather than a 500.
4. **Catalog CRUD classes** — `CourseListView/Create/Update/Delete`,
   `Department...`, `CourseName...`. They use `AdminRequiredMixin`,
   search/pagination, and forms that mirror database constraints.
5. **Material classes** — `MaterialListView`, `MaterialCreateView`,
   `MaterialUpdateView`, `MaterialDeleteView`, plus
   `_sync_material_courses`.
6. **Catalog request classes/functions** — list, approve, reject; only pending
   rows may be reviewed.
7. **UserListView and user actions** — toggle suspension, soft delete.
8. **Marketplace moderation** — listing list/delete, transaction list/cancel/
   delete, message list/toggle-removed.

### 2.4 Template architecture

All admin pages extend `templates/adminpanel/base_admin.html`, which extends
`base.html`, includes the admin confirmation modal, and loads
`static/js/admin.js`. The shared `admin_sidebar.html` supplies the /manage/
navigation. Admin list pages use `app-table`, pagination, status badges, and
empty states. `material_form.html` includes Select2 CDN CSS/JS and
`static/js/material_form.js` for the required course multi-select. There is no
inline JavaScript or CSS.

## 3. Key Workflows

### 3.1 Dashboard

1. `dashboard` requires `@admin_required`.
2. It computes the last seven days and four headline stats.
3. It fetches recent listings (with derived status), recent users, and pending
   transactions.
4. It fetches only pending CatalogRequests for the action widget, plus the
   total pending count.
5. The dashboard template renders stat cards, a pending transaction alert, the
   catalog request approve/reject table, and recent listings/users.
6. Request review actions are POSTs launched through the shared confirmation
   modal; no GET action mutates data.

### 3.2 Course, Department, and CourseName CRUD

1. List views support `q` search and, for courses, a department filter; they
   paginate at 20.
2. `CourseForm` validates positive course numbers. `CourseNameForm` disables the
   primary-key `course_name` field after creation because a rename would cascade
   to `Course.course_name`. `DepartmentForm` uppercases the abbreviation.
3. `CourseDeleteView` calls only `self.object.delete()`. The applied
   `CourseMaterial_ibfk_1` cascade removes link rows in MySQL. The
   `trigger_after_delete_course` trigger deletes an orphaned `CourseName` when
   no other Course uses it.
4. Deletion is POST-only through `AdminDeleteView` and the confirmation modal;
   `IntegrityError` is surfaced as a message.

### 3.3 Material create/edit and required CourseMaterial links

1. `MaterialForm` combines:
   - the `Material` parent row (`type`);
   - optional `Book` fields (`title`, `edition`, `isbn`, `year_published`);
   - a form-only required `courses` `ModelMultipleChoiceField`.
2. `CourseChoiceField` labels each course with abbreviation, number, and title;
   Select2 makes the long list searchable.
3. `clean()` enforces Book title/ISBN/year when `type == Book`, rejects duplicate
   ISBNs, and clears book fields for non-book materials. `type` is disabled after
   creation.
4. `MaterialCreateView.get_initial()` reads `?course_id=<id>` and pre-selects that
   course when reached from an admin course-detail page.
5. `MaterialCreateView`/`MaterialUpdateView.form_valid` wrap
   `super().form_valid()` and `_sync_material_courses()` in one
   `transaction.atomic()`.
6. `_sync_material_courses`:
   - deletes `CourseMaterial` links whose course is unchecked;
   - `update_or_create`s each selected course/material pair.
   This is a manual link-table sync because `CourseMaterial` is unmanaged and
   `Material` must not gain a `ManyToManyField`.
7. Material deletion is blocked while listings reference the material
   (`Listing_ibfk_2` is NO ACTION). The admin catches the `IntegrityError` and
   shows the configured message.

### 3.4 CatalogRequest review

1. `/manage/catalog-requests/` lists requests with search by title/ISBN and by
   requester username/email/name, plus status filtering.
2. `_review_catalog_request` fetches by ID, checks `status == Pending`, then sets:
   - `status = Approved|Rejected`;
   - `reviewed_at = timezone.now()`;
   - `reviewed_by = request.user`.
   It saves only those fields.
3. Approve/reject endpoints are `@admin_required` and `@require_POST`.
4. The dashboard uses the same endpoints through the reusable confirmation
   modal.
5. The requester can never set the review fields; the user form exposes only
   title/ISBN/note.

### 3.5 User suspension and soft delete

1. `UserListView` supports search and filters for active, suspended, and
   deleted accounts, plus role filter (admin/user).
2. `user_toggle_active`:
   - rejects self-suspension;
   - rejects deleted accounts (“Deleted accounts cannot be reactivated”);
   - flips `is_active` and saves only that field.
3. `user_delete`:
   - rejects self-deletion;
   - if already deleted, reports that;
   - otherwise sets `deleted_at = timezone.now()` and `is_active=False` and saves
     both fields. It never calls `account.delete()`.
4. Deleted and suspended are distinct:
   - Suspended: `is_active=False`, `deleted_at=None`, can be reactivated;
   - Deleted: `deleted_at` set, terminal in the admin UI.
5. Other users' listings/transactions/messages remain valid because the User row
   survives.

### 3.6 Marketplace moderation

1. `ListingListView` searches book title/seller username/email and filters by
   condition; it derives Available/Pending/Sold status per row.
2. `ListingDeleteView` is POST-only and catches dependent cart/order references.
3. `TransactionListView` searches buyer username/email and filters stored status;
   it maps statuses through `transaction_status`.
4. `transaction_cancel` permits only Proposed/Submitted, sets `status=Cancelled`,
   and saves only that field. It intentionally does **not** adjust listing
   inventory; `checkout_cart` owns inventory. This is a known operational
   limitation.
5. `MessageListView` searches content/sender/receiver and filters visibility.
   `message_toggle_removed` flips `is_deleted` and saves that field; it never
   hard-deletes.

### 3.7 Confirmation modal behavior

1. `components/_confirm_modal.html` is a single reusable modal shell with a
   `data-confirm-form` form and CSRF token.
2. Trigger buttons use `data-admin-confirm`, `data-action`, `data-title`,
   `data-message`, `data-confirm-label`, and `data-confirm-class`.
3. `static/js/admin.js` binds only those opt-in triggers, sets the modal text and
   form action, shows the modal, blocks submission when the action is missing,
   and clears state on `hidden.bs.modal`.
4. Destructive admin views are POST-only; a GET cannot mutate data.

## 4. Debugging Checklist

### 4.1 `/manage/` redirects a genuine administrator

1. **Symptom:** User sees the marketplace or login instead of the admin page.
2. **Causes:** The user is not authenticated; `is_admin=False` for a
   non-superuser; a custom superuser was created without `is_admin`; the admin
   URL is `/manage/` but the user tried `/admin/`.
3. **Fix:** Confirm `user.is_admin` or `user.is_superuser`. The custom admin
   accepts either. The Django `/admin/` site is separate and uses Django staff
   permissions, not the custom `/manage/` gate.

### 4.2 Material form rejects “Select at least one course”

1. **Symptom:** Saving a Material fails with the required course error.
2. **Causes:** No course selected; Select2 changed the hidden native select but
   the form did not submit a value; only a non-course value is selected.
3. **Fix:** Select at least one course. Confirm `material_form.js` is loaded and
   the `<select id="id_courses">` is present. The server-side required field is
   authoritative; the JS message is only UI feedback.

### 4.3 Material and course links do not persist

1. **Symptom:** The Material saves, but the course list is unchanged.
2. **Causes:** `_sync_material_courses` was not called; the form’s `courses`
   field was removed; an exception rolled back the atomic block; duplicate
   `CourseMaterial` link failed.
3. **Fix:** Inspect `MaterialCreateView.form_valid`/`MaterialUpdateView.form_valid`
   and `_sync_material_courses`. The link table is managed manually and requires
   `update_or_create`/delete logic; do not add a ManyToManyField or schema
   column.

### 4.4 `CourseMaterial` rows remain when deleting a course

1. **Symptom:** Delete fails with a foreign-key error, or links remain.
2. **Causes:** The applied `ON DELETE CASCADE` is absent; the request is a GET;
   a different constraint blocks the delete.
3. **Fix:** Verify the live FK rule in `information_schema`. The view must call
   only `self.object.delete()`; never manually cascade `CourseMaterial` in
   Python. `trigger_after_delete_course` handles an orphaned `CourseName`.

### 4.5 Course name cannot be edited

1. **Symptom:** The name input is disabled.
2. **Cause:** `CourseNameForm.__init__` intentionally disables the primary-key
   field after creation; renaming would cascade through `Course.course_name`.
3. **Fix:** Create a new CourseName and reassign courses; do not force a rename
   or alter the schema.

### 4.6 Material delete fails even with no listings

1. **Symptom:** The message says the material still has listings/course links.
2. **Causes:** A listing exists; a `CourseMaterial` FK still references it
   (that FK is CASCADE, so it should not block); another reference/constraint
   blocks the delete.
3. **Fix:** Query `Listing.objects.filter(material=material)` and
   `CourseMaterial.objects.filter(material=material)`. The listing reference is
   the expected blocker; remove/reassign through supported CRUD. Do not cascade
   in Python.

### 4.7 `CatalogRequest` review fails or edits the wrong row

1. **Symptom:** “Only pending requests can be reviewed,” or a 404.
2. **Causes:** The request was already approved/rejected; the ID is stale; the
   reviewer FK mapping is wrong (`reviewed_by_id` vs `reviewed_by`).
3. **Fix:** Use only pending rows and the exact request ID. Confirm the model
   maps `reviewed_by` with `db_column='reviewed_by'`. Approval/rejection is
   POST-only and admin-only.

### 4.8 A deleted user can be reactivated

1. **Symptom:** The UI offers reactivation, or a POST flips `is_active` for a
   deleted row.
2. **Cause:** The view did not check `deleted_at`.
3. **Fix:** `user_toggle_active` must reject `deleted_at is not None`. Deleted
   accounts are terminal in this UI; use a separate audited policy if they must
   be restored.

### 4.9 Admin delete returns a 500

1. **Symptom:** The page fails instead of showing a blocked-delete message.
2. **Causes:** A delete view does not extend `AdminDeleteView`; the exception is
   not `IntegrityError`; the request is GET; a trigger raises a different error.
3. **Fix:** Use `AdminDeleteView` (POST-only, catches `IntegrityError`), inspect
   the server log, and resolve dependent rows. Do not swallow arbitrary
   exceptions silently.

### 4.10 Transaction cancellation does not restore inventory

1. **Symptom:** Cancelling a Submitted transaction does not put copies back.
2. **Cause:** `transaction_cancel` only changes status; the procedure owns
   inventory and the comment explicitly forbids direct listing updates here.
3. **Status:** Known limitation. Document the restock process; do not add a
   Python quantity update without an approved design and concurrency review.

### 4.11 Admin modal does nothing

1. **Symptom:** Clicking an approve/delete button does not open or submit the
   modal.
2. **Causes:** `admin.js` is not loaded/served; the trigger lacks
   `data-admin-confirm` or `data-action`; Bootstrap bundle is missing; the base
   admin template was bypassed.
3. **Fix:** Confirm `base_admin.html` loads `admin.js` and the confirm modal,
   and that Bootstrap's bundle is loaded by `base.html`. Check the data
   attributes. The server must still enforce POST/admin permissions.

### 4.12 Search/pagination loses filters

1. **Symptom:** Page 2 resets the search.
2. **Cause:** A hand-built page link omits the query string.
3. **Fix:** Use `components/_pagination.html` and `{% querystring page=... %}`.
   Keep the filter state in the view context.

## 5. File Inventory

### 5.1 Application source

| File | Purpose |
|---|---|
| `apps/adminpanel/__init__.py` | Package marker |
| `apps/adminpanel/apps.py` | `AdminPanelConfig` (`/manage/` app) |
| `apps/adminpanel/models.py` | Intentionally model-free |
| `apps/adminpanel/forms.py` | Course/Department/CourseName/Material forms and course selector |
| `apps/adminpanel/views.py` | Dashboard, CRUD, CatalogRequest review, user/marketplace moderation |
| `apps/adminpanel/urls.py` | `/manage/` route map |
| `apps/common/permissions.py` | `is_admin_user`, `admin_required`, `AdminRequiredMixin` |

### 5.2 Admin templates

| File | Purpose |
|---|---|
| `templates/adminpanel/base_admin.html` | Admin shell; loads `admin.js` and confirm modal |
| `templates/adminpanel/dashboard.html` | Stats, pending requests, recent listings/users |
| `templates/adminpanel/course_list.html`, `course_form.html` | Course list/editor |
| `templates/adminpanel/department_list.html`, `department_form.html` | Department list/editor |
| `templates/adminpanel/coursename_list.html`, `coursename_form.html` | CourseName list/editor |
| `templates/adminpanel/material_list.html`, `material_form.html` | Material list/editor + Select2 courses |
| `templates/adminpanel/catalog_request_list.html` | CatalogRequest review queue |
| `templates/adminpanel/user_list.html` | Active/suspended/deleted user management |
| `templates/adminpanel/listing_list.html` | Listing moderation |
| `templates/adminpanel/transaction_list.html` | Transaction moderation |
| `templates/adminpanel/message_list.html` | Message visibility moderation |

### 5.3 Shared admin/static components

| File | Purpose |
|---|---|
| `templates/includes/admin_sidebar.html` | Admin navigation |
| `templates/components/_confirm_modal.html` | Reusable admin POST confirmation |
| `static/js/admin.js` | Scoped modal controller and state cleanup |
| `static/js/base.js` | Sidebar and submit spinner |
| `static/css/variables.css`, `static/css/styles.css` | Admin tables/forms/buttons |
| `templates/components/_form_field.html`, `_form_errors.html` | Shared form rendering |
| `templates/components/_status_badge.html`, `_stat_card.html` | Status/stat UI |
| `templates/components/_pagination.html`, `_empty_state.html` | Tables and empty states |
| `apps/catalog/models.py`, `apps/accounts/models.py`, `apps/marketplace/models.py`, `apps/messaging/models.py` | Unmanaged models operated on by admin |

### 5.4 Configuration/schema references

| File | Purpose |
|---|---|
| `config/urls.py` | Mounts `/manage/` separately from `/admin/` |
| `config/settings/base.py` | App registration and template/static config |
| `revisions.md` | CatalogRequest/CourseMaterial/User soft-delete DDL record |
| `docs/reference/schema.sql` | Authoritative legacy schema |

## 6. Known Limitations and Documentation Notes

1. **Transaction cancel does not restock inventory.** See 4.10; this is a
   deliberate separation from the procedure. It is documented, not changed.
2. **CatalogRequest approval does not create a catalog row.** The administrator
   must use the Material form afterward; this is a controlled workflow.
3. **Material type is immutable after creation**, and CourseName's primary key
   cannot be renamed. These are form-level safety rules matching the legacy
   foreign keys.
4. **No custom admin test suite is checked in.** Use `manage.py check` and the
   manual checks above; the deployment workflow does not run tests.
5. **Django `/admin/` is not the custom admin.** `/manage/` uses
   `is_admin`/`is_superuser`; `/admin/` uses Django staff permissions. Debug them
   separately.
