<!--
AI Citation
Description: Raw rubric asset compilation for the UVA Books final report:
             advanced SQL, database/app security, concurrency, deployment, and
             CRUD/filter/sort/CSV evidence extracted from the implementation.
Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-15.
Prompt Summary: "Phase 7 report assets: collect code, SQL, trigger definitions,
                  deployment commands, and explanations for the CS 4750 rubric
                  without modifying the application or database."
-->

# Final Report Asset Extraction — UVA Books

> **How to use this file:** This is not the final report. It is a working
> appendix of raw snippets and explanations for the final write-up. Code is
> copied from the implementation unless a section says it was retrieved from
> the live database. Secret values are deliberately omitted. The database is
> immutable; no SQL in this file should be run against the live schema except
> read-only verification.

## Rubric map

| Rubric area | Evidence in this file |
|---|---|
| Advanced SQL | Section 1: `checkout_cart`, PlacedOrders triggers, user/address trigger |
| Database-level security | Section 2: `django-app-user`, schema-scoped GRANT, proxy/runtime separation |
| Application-level security | Section 3: `@login_required`, `is_admin`, soft delete, CSRF/POST guards |
| Concurrency | Section 4: `transaction.atomic()`, `select_for_update()`, checkout re-checks |
| Deployment | Section 5: Cloud Run, GitHub Actions, Cloud SQL Proxy, WhiteNoise |
| CRUD/search/filter/sort/CSV | Section 6: marketplace and catalog implementations |

---

## 1. Advanced SQL

### 1.1 `checkout_cart` stored procedure call

**Feature:** the buyer checkout flow at `POST /checkout/`.

**Application source:** `apps/marketplace/views.py::checkout`.

The view owns the transaction boundary and row locks; the procedure owns the
database-side creation of the transaction, the `PlacedOrders` rows, inventory
decrements, and cart purchase state. The Python view does **not** loop over
sellers or insert `PlacedOrder` rows.

Exact call and result-set draining:

```python
# 12.2 The stored procedure owns the transaction/inventory update.
with connection.cursor() as cursor:
    cursor.callproc("checkout_cart", [cart.pk, user.pk])
    while cursor.nextset():
        pass

transaction_record = Transaction.objects.filter(cart=cart).first()
```

The outer view, including the locks and procedure call, is in section 4.

**How it reflects the database:**

- `Cart` stores the active basket. A cart is active only when
  `is_bought=False` and no `Transaction` references it.
- `Listing.quantity` is the inventory column; there is no `Listing.status`
  column.
- The procedure creates the `Transaction` row and, for each seller represented
  in the cart, one `PlacedOrders` row.
- Integration testing against the live procedure observed a `Submitted`
  transaction, `Unpaid` placed orders, `Cart.is_bought=True`, and decremented
  listing quantities. The procedure's definition body is database-owned and is
  not checked into this repository; the runtime application account could not
  retrieve it through `information_schema.ROUTINES`
  (`ROUTINE_DEFINITION` was `None`). Use the GCP console/DBA for the body.

**Report talking point:**

> The Django application does not implement checkout as a series of Python
> writes. It wraps the operation in `transaction.atomic()`, locks the affected
> cart and listing rows, validates inventory and seller state, and delegates the
> multi-table write to the MySQL stored procedure `checkout_cart`. This is the
> database-programming integration required by the rubric and keeps the
> application mapping (`managed = False`) separate from schema/procedure logic.

### 1.2 `trigger_update_transaction_to_paid`

**Purpose:** promote the parent buyer transaction to `Paid` only when every
seller’s `PlacedOrders` row for that transaction is `Paid`.

**Live trigger definition (comments normalized for display; logic verbatim):**

```sql
CREATE TRIGGER trigger_update_transaction_to_paid
AFTER UPDATE ON PlacedOrders
FOR EACH ROW
BEGIN
    DECLARE unpaid_count INT;

    -- Only fire if this specific PlacedOrder was just changed to 'Paid'
    IF NEW.order_status = 'Paid' AND OLD.order_status != 'Paid' THEN

        -- Count how many PlacedOrders for this transaction are still NOT 'Paid'
        SELECT COUNT(*) INTO unpaid_count
        FROM `PlacedOrders`
        WHERE transaction_id = NEW.transaction_id AND order_status != 'Paid';

        -- If there are zero unpaid orders left, update the parent Transaction
        IF unpaid_count = 0 THEN
            UPDATE `Transaction`
            SET status = 'Paid'
            WHERE transaction_id = NEW.transaction_id;
        END IF;

    END IF;
END;
```

**How the app relies on it:** `apps/marketplace/views.py::mark_placed_order_paid`
updates only the seller-owned `PlacedOrder.order_status` and saves
`update_fields=["order_status"]`. It never updates `Transaction.status`. The
trigger is what makes a multi-seller transaction `Paid`; the buyer’s
`transaction_status` presentation then maps `Paid` to **Completed**.

### 1.3 `trigger_mark_transaction_as_unpaid`

**Purpose:** reverse a fully paid parent transaction to `Submitted` when a
seller changes their share to `Unpaid`.

**Live trigger definition (comments normalized; logic verbatim):**

```sql
CREATE TRIGGER trigger_mark_transaction_as_unpaid
AFTER UPDATE ON PlacedOrders
FOR EACH ROW
BEGIN
    -- Only fire if this specific PlacedOrder was just changed to 'Unpaid'
    IF NEW.order_status = 'Unpaid' AND OLD.order_status != 'Unpaid' THEN

        -- If the parent Transaction was already 'Paid', reopen it as 'Submitted'
        UPDATE `Transaction`
        SET status = 'Submitted'
        WHERE transaction_id = NEW.transaction_id AND status = 'Paid';

    END IF;
END;
```

**How the app relies on it:** `mark_placed_order_unpaid` is seller-scoped and
POST-only. It sets the `PlacedOrder` to `Unpaid` and saves only that field. The
trigger handles the parent. If the parent was already `Submitted` (partial
payment), the trigger’s `AND status = 'Paid'` condition means it remains
`Submitted`; if the parent was `Paid`, it reopens. The buyer’s label mapping then
returns to **Pending**.

### 1.4 `trigger_after_delete_user`

**Purpose:** remove an orphaned `Address` after a physical `User` row delete.
This is the legacy database-side cascade pattern; the application’s normal
account deletion is soft and does not fire this trigger.

**Live trigger definition:**

```sql
CREATE TRIGGER trigger_after_delete_user
AFTER DELETE ON `User`
FOR EACH ROW
BEGIN
    DECLARE remaining_users_with_address INT;

    SELECT COUNT(*)
    INTO remaining_users_with_address
    FROM `User`
    WHERE address_id = OLD.address_id;

    IF remaining_users_with_address = 0 THEN
        DELETE FROM Address
        WHERE address_id = OLD.address_id;
    END IF;
END;
```

**How the app relies on it / caveat:**

- `apps/accounts/views.py::profile_delete` and
  `apps/adminpanel/views.py::user_delete` set `deleted_at` and
  `is_active=False`; they never call `user.delete()`. Consequently this trigger
  does not run for normal account deletion, preserving the address and all
  marketplace FKs.
- If an operator uses the Django admin or a direct hard delete, the trigger
  maintains address integrity. Application code must not manually cascade
  `Address` deletes.

### 1.5 Related trigger inventory

These were also read from live `information_schema.TRIGGERS`:

| Trigger | Table/event | Role |
|---|---|---|
| `trigger_after_update_user` | `User` AFTER UPDATE | If `address_id` changed and the old address has no remaining users, delete the orphan address |
| `trigger_after_delete_course` | `Course` AFTER DELETE | Delete the `CourseName` row if no courses remain with that name |
| `trg_book_year_insert` / `trg_book_year_update` | `Book` BEFORE INSERT/UPDATE | Reject negative or future `year_published` values |
| `trg_cart_last_updated_insert` / `trg_cart_last_updated_update` | `Cart` BEFORE INSERT/UPDATE | Reject `last_updated > CURRENT_TIMESTAMP` |
| `trg_listing_date_insert` / `trg_listing_date_update` | `Listing` BEFORE INSERT/UPDATE | Reject future `listing_date` values |

Extra rubric talking point: the application deliberately does not reproduce
these database cascades/validations in Python; it submits forms/ORM writes and
lets MySQL enforce the final rules.

---

## 2. Database Security (DB-Level)

### 2.1 Exact grant

From `SECURITY.md`:

```sql
GRANT ALL PRIVILEGES ON uvabook.* TO 'django-app-user'@'%';
FLUSH PRIVILEGES;
```

The command scopes the application login to the `uvabook` schema only. It cannot
read or modify other databases on the same MySQL instance. The `GRANT ALL` is
broad **within** `uvabook`, which the course rubric permits for the app’s CRUD
and stored-procedure work. A production-hardening follow-up would narrow it to
the exact `SELECT`/`INSERT`/`UPDATE`/`DELETE`/`EXECUTE` privileges needed and
remove `ALTER`/`DROP`.

### 2.2 Developer account vs end-user account

- **The MySQL account is for the application, not for end users.** The
  `django-app-user` credential is used by Django (locally and in Cloud Run) to
  connect to the schema. End users authenticate through Django/allauth/Google;
  they never receive a database username or password.
- **Developers** run the same application account through the local Cloud SQL
  Auth Proxy. The local `.env` uses:
  - `DB_NAME=uvabook`
  - `DB_USER=django-app-user`
  - `DB_HOST=127.0.0.1`
  - `DB_PORT=3307`
  Do not reproduce the password in the report.
- **DBA/operator** work (GRANT, DDL, procedure/trigger maintenance) is performed
  in the GCP console/Cloud SQL administrative session. Those credentials are not
  part of the repository or the application runtime.

### 2.3 Proxy identity vs MySQL identity

The Cloud SQL Auth Proxy is a network tunnel/authenticator, not a substitute for
the application’s MySQL login:

1. The proxy process authenticates to GCP using a service account
   (`sa-key.json` locally; the Cloud Run service account in production). This is
   the **infrastructure identity**.
2. Django still authenticates to MySQL separately as `django-app-user`. The
   proxy does not make Django a MySQL `root` user.
3. The production Cloud Run service account is attached with
   `--service-account` and the instance is attached with
   `--add-cloudsql-instances`; Django connects to
   `/cloudsql/<CONNECTION_NAME>` as `django-app-user`.
4. A MySQL root/administrative login, if used by the project owner to apply DDL
   and grants, is an operator-only step. The repository contains no root MySQL
   credential and the application never connects as MySQL `root`.

### 2.4 Configuration evidence

`config/settings/base.py` reads credentials from environment variables:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": env("DB_NAME", default="uvabook"),
        "USER": env("DB_USER", default=""),
        "PASSWORD": env("DB_PASSWORD", default=""),
        "HOST": env("DB_HOST", default="127.0.0.1"),
        "PORT": env("DB_PORT", default="3307"),
    }
}
```

`config/settings/prod.py` overrides the host/socket:

```python
DATABASES['default']['HOST'] = env('DB_HOST', default='dummy-instance')
DATABASES['default']['PORT'] = None
```

`SECURITY.md` records that `.env` and `sa-key.json` are gitignored, and
`.dockerignore` excludes them from the image build context. The local
`.env` contains secrets in the working copy but is not committed; never paste
those values into documentation.

### 2.5 Report talking point

> Database security is enforced at the account boundary: a dedicated
> `django-app-user` is granted privileges only on `uvabook`, while the Cloud SQL
> Proxy/Cloud Run service account is a separate GCP infrastructure identity.
> The web user never receives MySQL credentials. The `GRANT ALL` is deliberately
> schema-scoped for the class rubric, with a documented production hardening
> path to least privilege.

---

## 3. Application Security (App-Level)

### 3.1 `@login_required`

Representative exact snippets:

```python
# apps/accounts/views.py
@login_required
@require_POST
def profile_delete(request):
    ...
```

```python
# apps/messaging/views.py
@login_required
def inbox(request, user_id=None):
    ...

@login_required
@require_POST
def send_message(request, user_id):
    ...
```

```python
# apps/marketplace/views.py
@login_required
@require_POST
def checkout(request):
    ...

class OrderListView(LoginRequiredMixin, ListView):
    ...
```

`@login_required` sends anonymous users to allauth login and prevents direct
mutations. The public catalog/browse surfaces deliberately omit it. The custom
admin uses the stronger `AdminRequiredMixin`/`admin_required`.

### 3.2 `request.user.is_admin`

The central helper in `apps/common/permissions.py`:

```python
def is_admin_user(user):
    return bool(
        user.is_authenticated
        and (getattr(user, "is_admin", False) or user.is_superuser)
    )


def admin_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not is_admin_user(request.user):
            messages.error(request, "Administrator access is required for that page.")
            return redirect("marketplace:home")
        return view_func(request, *args, **kwargs)

    return _wrapped
```

`AdminRequiredMixin` applies the same rule to class-based admin views. The
base shell chooses the admin sidebar with:

```django
{% if user.is_admin or user.is_superuser %}
    {% include "includes/admin_sidebar.html" %}
{% else %}
    {% include "includes/user_sidebar.html" %}
{% endif %}
```

The admin sidebar is a UX convenience; the server-side permission checks above
are the actual control. A standard user is redirected with an error rather than
receiving admin data.

### 3.3 Soft delete (`is_active=False`)

Exact account deletion code:

```python
user = request.user

user.deleted_at = timezone.now()
user.is_active = False
user.save(update_fields=["deleted_at", "is_active"])

logout(request)
messages.success(request, "Your account has been deleted.")
return redirect("marketplace:home")
```

The admin user delete uses the same pattern:

```python
account.deleted_at = timezone.now()
account.is_active = False
account.save(update_fields=["deleted_at", "is_active"])
```

Soft-delete-aware queryset:

```python
class UserQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True, deleted_at__isnull=True)

    def deleted(self):
        return self.filter(deleted_at__isnull=False)
```

The OAuth guard in `apps/accounts/adapters.py` checks the same two fields before
allauth creates a login session:

```python
if user and user.pk and (user.deleted_at is not None or not user.is_active):
    blocked = True
```

If blocked, the adapter flashes a message and raises
`ImmediateHttpResponse(redirect("account_login"))`. The default manager includes
deleted rows for audit, while public/marketplace code uses
`User.objects.active()` where appropriate.

### 3.4 Method and CSRF discipline

- Every mutating form includes `{% csrf_token %}`.
- Delete/approve/mark-paid/reverse actions use `@require_POST`.
- `AdminDeleteView` sets `http_method_names = ["post"]`.
- The account delete form validates the exact string `DELETE` server-side; the
  modal’s disabled button is only a UX layer.
- All queries are ORM-parameterized; user input is not interpolated into the raw
  `checkout_cart` CALL (the arguments are bound via `cursor.callproc`).

### 3.5 Report talking point

> Authentication, authorization, and destructive-action controls are layered:
> Django login decorators gate user routes, the legacy `is_admin` flag (or
> `is_superuser`) gates every custom admin view, and account deletion is a
> reversible-for-history soft delete rather than a row delete. CSRF tokens and
> POST-only guards protect state changes, and the MySQL schema remains the final
> integrity authority.

---

## 4. Concurrency Evidence

### 4.1 Active-cart helper and checkout locks

Exact helper:

```python
def _active_cart_queryset(user):
    return Cart.objects.filter(
        user=user,
        is_bought=False,
        transaction__isnull=True,
    ).order_by("-last_updated", "-cart_id")


def _get_active_cart(user, for_update=False):
    queryset = _active_cart_queryset(user)
    if for_update:
        queryset = queryset.select_for_update()
    return queryset.first()
```

Exact checkout core (`apps/marketplace/views.py`):

```python
@login_required
@require_POST
def checkout(request):
    user = request.user

    try:
        with transaction.atomic():
            cart = _get_active_cart(user, for_update=True)
            if not cart:
                messages.error(request, "Your cart is empty.")
                return redirect("marketplace:cart")

            cart_items = list(
                CartListing.objects.filter(cart=cart).values(
                    "listing_id", "quantity"
                )
            )
            if not cart_items:
                messages.error(request, "Your cart is empty.")
                return redirect("marketplace:cart")

            listing_ids = [item["listing_id"] for item in cart_items]
            locked_listings = {
                listing.pk: listing
                for listing in Listing.objects.select_for_update()
                .select_related("seller")
                .filter(pk__in=listing_ids)
            }

            # Re-check inventory and seller state while the rows are locked.
            for item in cart_items:
                listing = locked_listings.get(item["listing_id"])
                if listing is None or listing.quantity < item["quantity"]:
                    messages.error(
                        request,
                        "Some items are no longer available in the requested quantity.",
                    )
                    return redirect("marketplace:cart")

                if (
                    not listing.seller.is_active
                    or listing.seller.deleted_at is not None
                ):
                    messages.error(
                        request,
                        "A seller in your cart is no longer active.",
                    )
                    return redirect("marketplace:cart")

            with connection.cursor() as cursor:
                cursor.callproc("checkout_cart", [cart.pk, user.pk])
                while cursor.nextset():
                    pass

            transaction_record = Transaction.objects.filter(cart=cart).first()

        # ... success message / redirect outside the atomic block ...
```

`cart_add` also locks the listing with `select_for_update()` before checking
quantity and adding/incrementing the cart line.

### 4.2 Why this prevents two buyers from purchasing the last copy

1. Each buyer has separate carts, so the `Cart` lock serializes work within a
   buyer’s own checkout and prevents a second checkout of the same cart. The
   active-cart filter (`is_bought=False`, no transaction) means a completed cart
   cannot be submitted again.
2. Both buyers’ checkouts attempt `Listing.objects.select_for_update()` on the
   same listing row. InnoDB grants an exclusive row lock to one transaction;
   the other waits.
3. The first transaction re-checks `listing.quantity`, invokes
   `checkout_cart`, decrements inventory, and commits.
4. The second transaction acquires the lock after the first commit, re-checks
   against the latest committed quantity, and sees insufficient stock. It
   redirects with an availability error and rolls back.
5. All locks are inside `transaction.atomic()`, so they release together on
   commit/rollback. A `DatabaseError` escapes the atomic block, rolls back, and
   is reported to the user.

This is the key concurrency argument for the report: row-level locking plus a
re-check after the lock, not a read-then-write race.

---

## 5. Deployment Instructions

### 5.1 Runtime architecture

- **Cloud Run service:** `uva-books`, region `us-east1`, publicly readable
  (`--allow-unauthenticated`), service account
  `cloud-run-sa@<PROJECT_ID>.iam.gserviceaccount.com`.
- **Database:** GCP Cloud SQL MySQL database `uvabook`; the app uses
  `django-app-user`, not MySQL root.
- **Container:** `Dockerfile` uses `python:3.11-slim`, installs
  `requirements.txt` plus Gunicorn, copies the project, runs
  `collectstatic --noinput --settings=config.settings.prod`, and starts:
  `gunicorn --bind :$PORT --workers 1 --threads 8 --timeout 0 config.wsgi:application`.
- **Static files:** WhiteNoise serves collected static files. `base.py` includes
  `WhiteNoiseMiddleware` immediately after `SecurityMiddleware`;
  `STATIC_ROOT=staticfiles/` and `STATICFILES_DIRS=static/`; the Docker build
  collects with production settings.
- **Settings:** `DJANGO_SETTINGS_MODULE=config.settings.prod`; production sets
  `DEBUG=False`, HTTPS redirect/secure cookies, trusted forwarded proto, and the
  Cloud SQL Unix socket host.

### 5.2 Exact `gcloud run deploy` command (from `.github/workflows/deploy.yml`)

```bash
gcloud run deploy uva-books \
  --source . \
  --region us-east1 \
  --allow-unauthenticated \
  --service-account="cloud-run-sa@${{ secrets.GCP_PROJECT_ID }}.iam.gserviceaccount.com" \
  --set-env-vars="DB_NAME=${{ secrets.DB_NAME }},DB_USER=${{ secrets.DB_USER }},DB_PASSWORD=${{ secrets.DB_PASSWORD }},DB_HOST=/cloudsql/${{ secrets.CLOUD_SQL_CONNECTION_NAME }},GOOGLE_CLIENT_ID=${{ secrets.GOOGLE_CLIENT_ID }},GOOGLE_CLIENT_SECRET=${{ secrets.GOOGLE_CLIENT_SECRET }},SECRET_KEY=${{ secrets.DJANGO_SECRET_KEY }},DJANGO_SETTINGS_MODULE=config.settings.prod" \
  --add-cloudsql-instances=${{ secrets.CLOUD_SQL_CONNECTION_NAME }}
```

In a manual shell, replace each `${{ secrets.X }}` with the real secret value or
use an equivalent `--env-vars-file`; never commit those values. `--source .`
causes Cloud Build to build the Dockerfile.

### 5.3 GitHub Actions pipeline

`.github/workflows/deploy.yml` runs on a push to `main`:

```yaml
name: Deploy to Cloud Run

on:
  push:
    branches: [ "main" ]

jobs:
  deploy:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout Code
        uses: actions/checkout@v4

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Set up Cloud SDK
        uses: google-github-actions/setup-gcloud@v2

      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy uva-books \
            --source . \
            --region us-east1 \
            --allow-unauthenticated \
            --service-account="cloud-run-sa@${{ secrets.GCP_PROJECT_ID }}.iam.gserviceaccount.com" \
            --set-env-vars="DB_NAME=${{ secrets.DB_NAME }},DB_USER=${{ secrets.DB_USER }},DB_PASSWORD=${{ secrets.DB_PASSWORD }},DB_HOST=/cloudsql/${{ secrets.CLOUD_SQL_CONNECTION_NAME }},GOOGLE_CLIENT_ID=${{ secrets.GOOGLE_CLIENT_ID }},GOOGLE_CLIENT_SECRET=${{ secrets.GOOGLE_CLIENT_SECRET }},SECRET_KEY=${{ secrets.DJANGO_SECRET_KEY }},DJANGO_SETTINGS_MODULE=config.settings.prod" \
            --add-cloudsql-instances=${{ secrets.CLOUD_SQL_CONNECTION_NAME }}
```

The pipeline does not run Django tests or `manage.py check`; run those locally
before pushing if the deployment must be gated on checks.

### 5.4 Cloud SQL Proxy startup for local development

The repository does **not** contain a checked-in proxy launcher. The observed
local configuration is:

```text
DB_HOST=127.0.0.1
DB_PORT=3307
DB_NAME=uvabook
DB_USER=django-app-user
```

Use the Cloud SQL Auth Proxy v2 command with the real connection name (the
connection name is injected as the `CLOUD_SQL_CONNECTION_NAME` secret in
production and is not reproduced here):

```bash
cloud-sql-proxy \
  --credentials-file=sa-key.json \
  --port 3307 \
  <PROJECT_ID>:<REGION>:<INSTANCE_NAME>
```

The legacy v1 binary syntax, if that is the installed client:

```bash
cloud_sql_proxy \
  -credential_file=sa-key.json \
  -instances=<PROJECT_ID>:<REGION>:<INSTANCE_NAME>=tcp:3307
```

`sa-key.json` is gitignored and excluded from the Docker context. In Cloud Run,
no proxy process is started inside the container; Cloud Run injects the Cloud
SQL socket via `--add-cloudsql-instances`, and `prod.py` sets
`DB_HOST=/cloudsql/<CONNECTION_NAME>` with `PORT=None`.

### 5.5 Deployment checklist

1. Confirm the Cloud SQL instance, database `uvabook`, schema/procedure/triggers,
   and `django-app-user` grants exist.
2. Confirm the Cloud Run service account can connect to the instance
   (Cloud SQL Client / instance connection permissions).
3. Configure GitHub secrets: `GCP_SA_KEY`, `GCP_PROJECT_ID`, `DB_NAME`,
   `DB_USER`, `DB_PASSWORD`, `CLOUD_SQL_CONNECTION_NAME`, `GOOGLE_CLIENT_ID`,
   `GOOGLE_CLIENT_SECRET`, and `DJANGO_SECRET_KEY`.
4. Ensure the Google OAuth authorized redirect URI includes the Cloud Run host
   plus `/accounts/google/login/callback/`.
5. Locally run `python manage.py check`,
   `python manage.py check_db`, and
   `python manage.py collectstatic --noinput --settings=config.settings.prod`.
6. Push to `main`; GitHub Actions authenticates, builds, and deploys.
7. Verify `https://<cloud-run-host>/`, login, catalog, checkout, and static
   styling. WhiteNoise must be serving `/static/`; no separate web server is
   required.
8. Inspect Cloud Run logs for Django/allauth errors and Cloud SQL connection
   failures.

### 5.6 Deployment caveats observed in the repository

- `README.md` and `requirements.txt` are UTF-16 encoded in the working tree.
  `requirements.txt` is consumed by the Docker build; if a fresh `pip install`
  reports invalid requirement lines, re-save the file as UTF-8 (a tooling fix,
  not a schema change). This documentation does not modify it.
- The actual Cloud SQL connection name and all secrets are intentionally absent
  from the repository; use the secret values.
- The workflow deploys on every push to `main` and does not run a test gate.

---

## 6. CRUD, Search, Sort, Filter, and CSV Implementations

### 6.1 CRUD examples

- **Listings:** `ListingCreateView`, `ListingUpdateView`, and
  `ListingDeleteView` in `apps/marketplace/views.py`. Create sets seller/date
  server-side; update/delete restrict the queryset to the seller.
- **Catalog:** adminpanel `Course*`, `Department*`, `CourseName*`, and
  `Material*` Create/Update/Delete classes in `apps/adminpanel/views.py`.
- **CatalogRequest:** user create in `CatalogRequestCreateView`; admin
  approve/reject transitions in `apps/adminpanel/views.py`.
- **Messages:** create via `send_message`; update via `edit_message`; delete via
  `delete_message` (soft `is_deleted=True`).
- **Users:** profile update via `profile_edit`; soft delete via
  `profile_delete`; admin suspend/delete via `user_toggle_active`/`user_delete`.

### 6.2 Marketplace listing CSV

`apps/marketplace/views.py::my_listings_csv`:

```python
@login_required
def my_listings_csv(request):
    listings, _, _ = _my_listings_data(request)

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    filename = f"uvabooks-my-listings-{timezone.localdate():%Y%m%d}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow([
        "Listing ID", "Title", "Course(s)", "Price", "Condition",
        "Quantity", "Status", "Listed Date",
    ])
    for listing in listings:
        writer.writerow([
            listing.pk,
            material_label(listing.material),
            ", ".join(listing.course_label_list),
            listing.unit_price,
            listing.get_listing_condition_display(),
            listing.quantity,
            listing.status_label,
            listing.listing_date,
        ])
    return response
```

The table and CSV share `_my_listings_data`, so the download reflects the current
status filter and sort. The My Listings template preserves the query string with
`{% querystring %}`.

### 6.3 Catalog course CSV

`apps/catalog/views.py::course_list_csv`:

```python
def course_list_csv(request):
    courses = _filtered_courses(request)

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    filename = f"uvabooks-courses-{timezone.localdate():%Y%m%d}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow(
        ["Department", "Course Number", "Course Title", "Credits", "Description"]
    )
    for course in courses.iterator():
        writer.writerow([
            course.department.department_abbr,
            course.course_number,
            course.course_name.course_name,
            course.course_name.credits,
            course.course_name.description or "",
        ])
    return response
```

### 6.4 Search/filter/sort evidence

- **Browse Listings:** `BrowseListView` supports `q`, department, condition
  checkboxes, min/max price, and four sort modes, with 12-row pagination.
- **My Listings:** `_my_listings_data` derives status and supports
  Available/Pending/Sold filters plus newest/oldest/price sorts, 20-row
  pagination.
- **My Orders:** `OrderListView` supports exact order-ID/title search, friendly
  status tabs/dropdown, and 10-row pagination; tab counts reflect search.
- **Orders Received:** `SellerSalesView` supports order-ID/buyer-name/
  own-book-title search, Unpaid/Paid filter, and 10-row pagination; the table
  preserves Mark as Paid/Unpaid and Message Buyer.
- **Admin lists:** Course/Department/CourseName/Material/User/Listing/
  Transaction/Message list views each implement search and relevant filters
  with 20-row pagination.
- **CSV export:** both catalog and My Listings use the Python `csv` module,
  UTF-8 BOM, `Content-Disposition: attachment`, and the same filtered helper as
  their table.

### 6.5 Report talking point

> CRUD is implemented through Django forms and class-based/function views, not
> manual SQL. The marketplace and catalog demonstrate database-backed search,
> status/condition filters, multi-field sorting, pagination that preserves GET
> state, and filtered CSV exports with Excel-compatible UTF-8 BOMs. Derived
> presentation statuses avoid schema changes (no `Listing.status`).

---

## 7. Known Gaps / Honest Limitations for the Report

These are documented observations from the implementation and live database;
none are silently fixed in this documentation-only phase.

1. **Procedure body not in the repository.** `checkout_cart` is a live database
   object; the runtime account cannot read its definition. The report can
   describe the integration contract and observed behavior, but the exact body
   should be retrieved by the project owner/DBA from the GCP console.
2. **No checked-in Cloud SQL Proxy launcher.** The repository proves the local
   endpoint (`127.0.0.1:3307`) and uses the proxy externally, but the exact
   command is not committed. Section 5.4 provides the standard command with
   placeholders.
3. **Local-signup adapter mismatch.** `CustomAccountAdapter.is_open_for_signup`
   returns `True` while its docstring says local signup is closed. Tests should
   verify whether `/accounts/signup/` is intentionally reachable.
4. **`/catalog/materials/` is a placeholder** returning raw HTML:
   `HttpResponse("<h1>Placeholder: Material List</h1>")`.
5. **Checkout surfaces raw database errors.** The view includes `exc` in the
   user-facing message. Good for development; in production it can expose SQL
   details and should be logged (not changed here).
6. **Admin transaction cancellation does not restore inventory.** It only sets
   `status=Cancelled`; `checkout_cart` owns stock. This is a known operational
   limitation.
7. **Schema-limited UI fields.** No image columns (listing placeholders), no
   fee/tax columns (cart `$0.00`), no `Message` read column (session unread),
   no Listing.status (derived), no Message/listing FK.
8. **Left-pane chat snippet is stale after edit/delete until reload.** The
   conversation history updates AJAX-side; the summary sidebar is server-rendered.
9. **No checked-in automated test suite or CI test gate.** The GitHub Actions
   workflow deploys directly; `manage.py check` and manual integration checks are
   the available verification.
10. **`README.md`/`requirements.txt` encoding.** Both are UTF-16 in the working
    tree; if tooling mishandles requirements, re-save as UTF-8. Do not include
    local secrets from `.env`.
