# Database Revisions

> **Status: APPLIED on 2026-11-07.** The project owner executed the three
> approved changes in the GCP Cloud SQL `uvabook` database. This file is kept
> as the execution record. **Do not run these statements again.**

## Applied changes and code that depends on them

| # | Change | Applied | Verified |
|---|--------|---------|----------|
| 1 | `CatalogRequest` table | 2026-11-07 | Columns, FKs and status enum match the model |
| 2 | `CourseMaterial_ibfk_1` -> `ON DELETE CASCADE` | 2026-11-07 | `DELETE_RULE = CASCADE` |
| 3 | `User.deleted_at DATETIME(6) NULL` | 2026-11-07 | Column exists and is nullable |

Application code that now relies on these decisions:

- `apps.catalog.models.CatalogRequest` (unmanaged mapping).
- `apps.catalog.views.CatalogRequestCreateView` / `/catalog/requests/new/`.
- `apps.adminpanel.views.CatalogRequestListView`, approve/reject actions, and
  the dashboard widget.
- `apps.accounts.models.User.deleted_at` and `UserQuerySet.active()/.deleted()`;
  `apps.accounts.views.profile_delete` and `apps.adminpanel.views.user_delete`
  perform soft deletes only.
- `apps.accounts.adapters.CustomSocialAccountAdapter.pre_social_login` rejects
  inactive or soft-deleted Google accounts.
- `apps.adminpanel.views.CourseDeleteView` relies on the database cascade for
  `CourseMaterial`; no Python-side cascade is performed.

---

## 1. CatalogRequest table (APPLIED)

**Feature:** users can request a material or course that is missing from the
catalog; administrators review the queue and approve or reject each request.

**Applied DDL (historical record — do not re-run):**

```sql
CREATE TABLE CatalogRequest (
    request_id INT AUTO_INCREMENT,
    requester_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    isbn CHAR(13) NULL,
    note TEXT NULL,
    status ENUM('Pending', 'Approved', 'Rejected') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMP NULL,
    reviewed_by INT NULL,
    PRIMARY KEY (request_id),
    FOREIGN KEY (requester_id) REFERENCES `User`(user_id),
    FOREIGN KEY (reviewed_by) REFERENCES `User`(user_id),
    CONSTRAINT chk_catalog_request_status
        CHECK (status IN ('Pending', 'Approved', 'Rejected'))
);
```

`CatalogRequest` is mapped with `managed = False` and `db_table = 'CatalogRequest'`.
The model never issues DDL.

**Workflow:**

1. A signed-in user submits the form at `/catalog/requests/new/`.
2. `requester` is taken from the session; `status` starts as `Pending`.
3. An administrator reviews at `/manage/catalog-requests/` or directly from the
   dashboard widget.
4. Approve/Reject writes `status`, `reviewed_at = NOW()` and `reviewed_by`.
5. The requester sees the status on the same request page.

---

## 2. Account deletion: soft delete (OPTION B APPLIED)

**Feature:** an account can be "deleted" without destroying marketplace history.

**Applied DDL (historical record — do not re-run):**

```sql
ALTER TABLE `User`
    ADD COLUMN deleted_at DATETIME(6) NULL DEFAULT NULL;
```

**Architectural rule (also recorded in CLAUDE.md):**

1. Never call `user.delete()`.
2. Set `user.deleted_at = timezone.now()` and `user.is_active = False`, then
   `user.save(update_fields=["deleted_at", "is_active"])`.
3. Django's `ModelBackend` rejects `is_active=False` on every request.
4. `CustomSocialAccountAdapter.pre_social_login` rejects inactive or
   soft-deleted Google accounts.
5. The user row and all listing/transaction/message foreign keys remain valid.
6. Admin user management displays **Deleted** (`deleted_at` set) separately
   from **Suspended** (`is_active=False`, no `deleted_at`).

**Historical alternatives (not used):**

- Option A (refuse deletion while history exists) was replaced by this soft
  delete.
- Option C (cascading deletes on listings, carts, messages and transactions)
  was rejected because it destroys financial and message history.

---

## 3. CourseMaterial cascade (APPLIED)

**Finding:** the live database had `CourseMaterial_ibfk_1` with
`DELETE_RULE = NO ACTION`, so deleting a course with required materials failed.

**Applied DDL (historical record — do not re-run):**

```sql
ALTER TABLE CourseMaterial DROP FOREIGN KEY CourseMaterial_ibfk_1;
ALTER TABLE CourseMaterial
    ADD CONSTRAINT CourseMaterial_ibfk_1
    FOREIGN KEY (course_id) REFERENCES Course(course_id)
    ON DELETE CASCADE ON UPDATE NO ACTION;
```

**Verified behaviour:** `CourseDeleteView` calls only `self.object.delete()`.
MySQL now removes the related `CourseMaterial` rows, and
`trigger_after_delete_course` removes an orphaned `CourseName`. The Python code
must continue to avoid manually deleting `CourseMaterial` rows.

---

## 4. Material deletion remains intentionally blocked

`Listing_ibfk_2` is still `NO ACTION`, so a material that has listings cannot
be deleted. This is correct referential integrity, not a defect: remove or
reassign the listings first. No schema change is requested for this item.
