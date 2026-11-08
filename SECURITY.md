# Security Notes — UVA Books

This document records the database-level and application-level controls required
by the CS 4750 rubric. It describes the intended production posture; it does not
contain credentials.

## 1. Database access control

The Django application never connects as MySQL `root`. It uses a dedicated
application account whose privileges are scoped to the `uvabook` schema:

```sql
GRANT ALL PRIVILEGES ON uvabook.* TO 'django-app-user'@'%';
FLUSH PRIVILEGES;
```

Why this matters:

1. `ON uvabook.*` limits the account to this one schema. It cannot read or
   modify other databases hosted by the same MySQL instance.
2. `GRANT ALL` is still broad **within** the schema, which the course rubric
   requires for the application's CRUD and stored-procedure work. A production
   system handling sensitive data should narrow this further (for example,
   `SELECT, INSERT, UPDATE, DELETE, EXECUTE` only, with no `ALTER`/`DROP`).
3. The DB user and password are supplied through environment variables
   (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`) and are never
   committed. `.env` and `sa-key.json` are covered by `.gitignore` and excluded
   from the Docker build context by `.dockerignore`.
4. Production runs behind Cloud Run and reaches Cloud SQL through the
   configured host/socket; TLS and Cloud SQL IAM should be enabled at the
   infrastructure layer.

## 2. Application-level authorization

### 2.1 Authentication required

`@login_required` protects account settings, carts, checkout, order history,
listing management and messaging. Anonymous visitors can read the public
landing page, marketplace browse/listing detail and catalog surfaces, but
cannot mutate marketplace data.

### 2.2 Administrator checks

Every custom `/manage/` view is protected by one of:

- `apps.common.permissions.admin_required` for function views, and
- `AdminRequiredMixin` for class-based views.

Both require an authenticated user whose legacy `is_admin` flag is truthy (or
who is a Django superuser). Standard users are redirected with an error
message; they never reach the admin templates or actions. The sidebars are
also role-aware, so admin navigation is not rendered for ordinary users.

### 2.3 CSRF and HTTP method discipline

1. Django's `CsrfViewMiddleware` is enabled, and every POST form includes
   `{% csrf_token %}`.
2. Destructive and state-changing admin actions are POST-only:
   - `AdminDeleteView` sets `http_method_names = ["post"]`.
   - User suspend/delete, transaction cancel and message remove/restore use
     `@require_POST`.
3. Profile deletion requires an exact, server-validated `DELETE` confirmation
   in addition to the disabled client-side button.

### 2.4 Data access and validation

1. All reads and writes go through Django's ORM, which parameterizes queries.
   No user input is interpolated into raw SQL.
2. Django forms validate required fields, formats (phone, ZIP, ISBN), value
   ranges and uniqueness before the database is touched; inline errors are
   shown under each field.
3. The custom admin `MaterialForm` validates the Material/Book split and
   rejects duplicate ISBNs.
4. Database constraints remain the final authority: `CHECK` constraints,
   `UNIQUE` keys, `NO ACTION` foreign keys and the address/course triggers
   are never bypassed by the application.

### 2.5 Concurrency and integrity

The checkout flow wraps the `checkout_cart` stored procedure in
`transaction.atomic()`, locks the active cart and the affected listing rows
with `select_for_update()`, and re-checks quantities and seller status before
calling the procedure. This prevents two buyers from spending the same
inventory in a race. A cart is considered active only while `is_bought=False`
and no `Transaction` row references it, so a completed checkout cannot be
submitted a second time. Cart timestamps are written with a one-second
database-side offset to satisfy the no-future `last_updated` triggers.
Account and admin multi-row operations that touch both legacy and allauth
tables also use `transaction.atomic()`.

### 2.6 Account deletion is a soft delete

`User.deleted_at` was approved and applied on 2026-11-07. Account deletion
never calls `user.delete()`:

1. The account deletion view sets `deleted_at = NOW()` and `is_active = False`.
2. Django's `ModelBackend` rejects inactive accounts on every subsequent
   request, invalidating other sessions.
3. `CustomSocialAccountAdapter.pre_social_login` rejects Google sign-ins for
   inactive or soft-deleted accounts before allauth creates a login session.
4. The `User` row and all listing, transaction and message foreign keys remain
   valid, so other users' order history is preserved.
5. Admin user management distinguishes **Suspended** (`is_active=False` with no
   `deleted_at`) from **Deleted** (`deleted_at` set). Deleted accounts cannot be
   reactivated through the admin UI.
6. Public-facing queries should use `User.objects.active()`; the default manager
   intentionally includes deleted rows so administrators can audit them.

The application deliberately does **not** cascade or hard-delete legacy rows in
Python. The DDL and verification record are in `revisions.md`.

### 2.7 Catalog requests

Users can submit a `CatalogRequest` (title, optional ISBN and note) at
`/catalog/requests/new/`. The requester is taken from the authenticated session,
and the review fields (`status`, `reviewed_at`, `reviewed_by`) are only written
by the `admin_required` approve/reject actions. Requesters can therefore never
self-approve a request.

## 3. Secrets and deployment

- Never commit `.env`, `sa-key.json`, OAuth client secrets or database
  passwords.
- Rotate the Google OAuth client secret and DB password if they are ever
  exposed.
- Set `DEBUG=False` and a real `SECRET_KEY` in production; production settings
  already redirect HTTP to HTTPS, mark cookies secure and trust Cloud Run's
  forwarded-proto header.
