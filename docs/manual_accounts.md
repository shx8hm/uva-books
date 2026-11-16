<!--
AI Citation
Description: DevOps and debugging manual for the UVA Books accounts app, covering
             the legacy User/Address mappings, Google OAuth, profile editing,
             and soft-delete account lifecycle.
Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-15.
Prompt Summary: "Phase 7: document how accounts views, models, adapters, forms,
                  templates, and allauth interact; include OAuth and soft-delete
                  workflows, debugging checklists, and a complete file inventory."
-->

# Accounts — DevOps & Debugging Manual

## 1. Scope

The accounts app owns authentication identity and contact information for every
UVA Books user. It maps the legacy MySQL `User` and `Address` tables, integrates
Google OAuth through `django-allauth`, and implements the approved soft-delete
lifecycle (the `User.deleted_at` column plus `is_active=False`). It does not own
marketplace data, but every `Listing`, `Transaction`, `Cart` and `Message` points
back to `accounts.User`.

The authoritative schema remains `docs/reference/schema.sql` plus the approved
extensions recorded in `revisions.md`. Every model in this app has
`managed = False`; no migration in this app creates or alters the legacy tables.

## 2. Architecture Overview

### 2.1 Data model

`apps/accounts/models.py` defines two unmanaged models:

1. **`Address`** maps the legacy `Address` table. Its fields are
   `address_line_1`, `address_line_2`, `city`, `state`, `zip`, and `country`.
   The database has a unique key over all six address components, which is
   represented by `Meta.unique_together`. `Address.__str__` renders a readable
   single-line address for selects and administration.
2. **`User`** extends `AbstractUser` and is the project's `AUTH_USER_MODEL`
   (`accounts.User`). The legacy primary key is `user_id`; username, email,
   first/last name, phone, address, `is_admin`, and the inherited authentication
   fields are mapped explicitly. The inherited `groups` and `user_permissions`
   relations require the Django join tables described in the model comments;
   the core marketplace does not depend on those relations.

### 2.2 Soft-delete-aware manager

`UserQuerySet` provides two explicit scopes:

1. `User.objects.active()` returns `is_active=True` and
   `deleted_at__isnull=True`. Public and marketplace queries use this scope when
   they need to exclude suspended or deleted sellers.
2. `User.objects.deleted()` returns rows with a non-null `deleted_at` for audit
   and administration.

The default manager intentionally sees every row, because the custom `/manage/`
admin pages must display deleted accounts separately from ordinary suspended
accounts. `CustomUserManager` inherits `DjangoUserManager` and auto-creates a
placeholder `Address` plus a placeholder phone number when
`createsuperuser`/user creation is called without those legacy NOT NULL fields.

### 2.3 Authentication and URL wiring

The relevant settings are in `config/settings/base.py`:

- `AUTH_USER_MODEL = 'accounts.User'`
- `django.contrib.auth.backends.ModelBackend` and allauth's
  `AuthenticationBackend`
- `SITE_ID = 1` plus the Google provider in `SOCIALACCOUNT_PROVIDERS`
- `SOCIALACCOUNT_ADAPTER = 'apps.accounts.adapters.CustomSocialAccountAdapter'`
- `ACCOUNT_ADAPTER = 'apps.accounts.adapters.CustomAccountAdapter'`
- `ACCOUNT_FORMS = {'login': 'apps.accounts.forms.LoginForm'}`

`config/urls.py` mounts the profile views at the root and allauth under
`/accounts/`:

| URL | View | Purpose |
|---|---|---|
| `/profile/` | `accounts:profile` | Read-only account overview |
| `/profile/edit/` | `accounts:profile_edit` | Edit name, phone, and address |
| `/profile/delete/` | `accounts:profile_delete` | POST-only soft delete |
| `/accounts/login/` | allauth | Login (Google OAuth or local password) |
| `/accounts/google/login/` | allauth | Start the Google OAuth handshake |
| `/accounts/google/login/callback/` | allauth | Google callback |
| `/accounts/logout/` | allauth | Logout |

The templates extend the global `templates/base.html` shell. The shell chooses
the user or admin sidebar based on `user.is_admin or user.is_superuser`.

### 2.4 Adapters and form layer

1. `CustomSocialAccountAdapter.pre_social_login` rejects:
   - an already-linked account with `deleted_at` set or `is_active=False`;
   - a new social login whose email matches an existing deleted/inactive row.
   On rejection it raises `ImmediateHttpResponse(redirect("account_login"))`
   after a message, so allauth never creates a new authenticated session.
2. `CustomSocialAccountAdapter.save_user` creates or reuses the shared placeholder
   `Address` (`Update your address`, Charlottesville, VA 22904, USA), assigns
   `phone_number="000-000-0000"` and `is_admin=False`, then delegates to the
   default adapter.
3. `CustomAccountAdapter.is_open_for_signup` currently returns `True`. The
   surrounding comments describe local signup as closed; this is a documented
   behavior/comment mismatch (see section 6).
4. `ProfileForm` edits only first name, last name, and phone. Username and email
   are deliberately excluded because they come from the identity provider.
5. `AddressForm` normalizes state/country casing and validates the legacy column
   widths (state two letters, country three letters, ZIP formats).
6. `DeleteAccountForm` requires the exact string `DELETE`; the server validates
   the same value that `static/js/profile.js` validates in the modal.

### 2.5 Template/static map

`templates/account/login.html` is the allauth login override. It presents the
Google button as the primary path and the local username/password form as a
fallback. `templates/accounts/profile.html` is the read-only account overview,
and `profile_edit.html` renders the two ModelForms. The delete-account modal is a
reusable include (`components/_delete_account_modal.html`) and its controller is
`static/js/profile.js`. The profile page opts into that script through
`{% block extra_js %}`; the script is external, not inline.

## 3. Key Workflows

### 3.1 Google OAuth: first-time user

1. The visitor selects **Continue with Google** in
   `templates/account/login.html`; `{% provider_login_url 'google' %}` generates
   the allauth provider URL.
2. The browser is redirected to Google. The configured redirect URI must match
   the Google Console value, normally
   `https://<host>/accounts/google/login/callback/` (or the local equivalent).
3. Google redirects the authorized code back to allauth. allauth creates a
   `SocialLogin` object and calls `CustomSocialAccountAdapter.pre_social_login`.
4. For a new user, `pre_social_login` has no linked `User` yet, so it checks
   whether the supplied email matches an existing active account. A deleted or
   inactive match is rejected with a message and a redirect to `account_login`.
5. `save_user` runs for the new user. It gets or creates the shared placeholder
   `Address`, attaches `phone_number="000-000-0000"` and `is_admin=False`, and
   lets the default adapter create the legacy `User` row and the allauth
   `socialaccount_socialaccount` link.
6. The user is logged in through the allauth/ModelBackend stack and redirected
   to `/` (or the `next` target). Future requests use `request.user`.

### 3.2 Google OAuth: returning user

1. The social account is already linked to a `User` row.
2. `pre_social_login` sees `user.pk`; it rejects the login if `deleted_at` is set
   or `is_active=False`.
3. Otherwise the default logged-in session is created. The user's saved profile
   and address remain untouched.

### 3.3 Profile update

1. `/profile/edit/` is `@login_required`. The GET path binds `ProfileForm` to the
   current user and `AddressForm` to `request.user.address`.
2. On POST, both forms validate. The view opens `transaction.atomic()`.
3. If the current address is shared with another user (normally the OAuth
   placeholder), the view does **not** edit the shared row. It calls
   `Address.objects.get_or_create(...)` with the submitted address values and
   reassigns `user.address` to the resulting private/shared row. This prevents
   one account from changing another account's address.
4. If the address is private, `address_form.save()` updates it normally.
   `user_form.save()` then writes the profile fields.
5. An `IntegrityError` (for example, a duplicate full address or an unexpected
   unique conflict) becomes a user-facing error message; otherwise a success
   message is flashed and the browser returns to `/profile/`.

### 3.4 Account soft delete

1. The profile danger-zone button opens `#deleteAccountModal`.
2. `static/js/profile.js` disables the final button until the input matches
   `DELETE` exactly. The modal resets on `hidden.bs.modal` and
   `shown.bs.modal`.
3. The form POSTs to `/profile/delete/`, which is `@login_required` and
   `@require_POST`. `DeleteAccountForm` repeats the exact-string check on the
   server.
4. The view sets:

   ```python
   user.deleted_at = timezone.now()
   user.is_active = False
   user.save(update_fields=["deleted_at", "is_active"])
   ```

   It never calls `user.delete()`. The `User` row, listings, transactions, and
   messages remain valid.
5. `logout(request)` flushes the session; the success message is flashed after
   logout so it survives into the new session. The browser is redirected to the
   public marketplace home.
6. A soft delete does **not** fire `trigger_after_delete_user`, because no row is
   physically deleted. The address row is retained. This is intentional for
   auditability; a later hard delete of the User row (not exposed in the app)
   would let the trigger remove an orphaned address.

## 4. Debugging Checklist

### 4.1 OAuth sign-up returns `IntegrityError` for `address_id` or `phone_number`

1. **Symptom:** Google callback results in a 500, and the log mentions
   `User.address_id cannot be null` or `User.phone_number cannot be null`.
2. **Likely causes:** `save_user` did not reach the placeholder-address branch;
   the `Address` table has no matching row; or a custom allauth adapter was
   overridden in settings.
3. **Fix:** Confirm `SOCIALACCOUNT_ADAPTER` is
   `apps.accounts.adapters.CustomSocialAccountAdapter`. Confirm the placeholder
   address exists or can be created. Do not add columns or make the legacy
   columns nullable in application code. Inspect the allauth exception log.

### 4.2 Google reports `redirect_uri_mismatch`

1. **Symptom:** Google shows an error before the callback; Django never receives
   the request.
2. **Likely causes:** The authorized redirect URI in Google Cloud does not match
   the actual scheme/host/path; production is using a different `ALLOWED_HOSTS`
   or site domain; HTTP vs HTTPS mismatch.
3. **Fix:** Register the exact callback URL
   `/accounts/google/login/callback/` for each host (localhost and the Cloud Run
   hostname). Confirm `django_site` and `SITE_ID`; in production, confirm
   `SECURE_PROXY_SSL_HEADER` and `SECURE_SSL_REDIRECT`.

### 4.3 A deleted or suspended user can still sign in through Google

1. **Symptom:** The user completes Google but reaches an authenticated page.
2. **Causes:** An old adapter is active; the user row was reactivated manually;
   the email match is on a different caseless value.
3. **Fix:** Verify the custom adapter is loaded and `pre_social_login` checks both
   `deleted_at` and `is_active`. Query the row with `User.objects.deleted()`.
   Never reactivate a deleted account through the admin UI.

### 4.4 Profile edit changes another user's address

1. **Symptom:** Two OAuth users show the same placeholder address; editing one
   appears to alter the other.
2. **Cause:** The shared-address branch was bypassed, or `current_address` was
   mutated directly instead of being reassigned.
3. **Fix:** Confirm the view checks
   `current_address.users.exclude(pk=user.pk).exists()` and uses
   `Address.objects.get_or_create(...)` before assigning `user.address`.
   The database unique key over all address components is the final guard.

### 4.5 Phone/ZIP validation rejects a valid-looking value

1. **Symptom:** Inline errors such as “Enter a phone number with 7 to 15
   digits” or “Enter a ZIP code...”.
2. **Causes:** The HTML maxlength is only 15/10, or the input contains
   unsupported punctuation.
3. **Fix:** Match `PHONE_PATTERN` and `ZIP_PATTERN` in `apps/accounts/forms.py`.
   A phone must contain 7–15 digits; ZIP must be five digits or five plus four.

### 4.6 Delete modal button stays disabled

1. **Symptom:** The modal opens, but the final button never enables.
2. **Causes:** `static/js/profile.js` is not loading (static/WhiteNoise issue), or
   the input does not equal the literal string `DELETE`.
3. **Fix:** Confirm the profile page includes `js/profile.js` through
   `extra_js`, and that `collectstatic`/WhiteNoise serves it in production.
   The server independently rejects a wrong value, so this is not a security
   gate.

### 4.7 `User` groups/permissions tables are missing

1. **Symptom:** A query involving `user.groups` or `user.user_permissions`
   raises a missing-table error.
2. **Cause:** Those Django-managed join tables are not part of the legacy schema.
3. **Fix:** The marketplace does not require them. If a feature genuinely needs
   Django permissions, create the managed join tables in a separate, explicitly
   approved operation; do not add columns to the legacy `User` table.

### 4.8 Account deletion leaves the address behind

1. **Symptom:** `deleted_at` is set, but the linked `Address` still exists.
2. **Cause:** Soft delete does not physically delete the User row, so
   `trigger_after_delete_user` does not fire.
3. **Fix:** This is expected. Do not manually cascade-delete the address from
   Python. If the product later requires address cleanup, it needs an approved
   retention policy/DDL, not a silent workaround.

## 5. File Inventory

### 5.1 Application source

| File | Purpose |
|---|---|
| `apps/accounts/__init__.py` | Package marker |
| `apps/accounts/apps.py` | `AccountsConfig` registration |
| `apps/accounts/models.py` | `Address`, `User`, `UserQuerySet`, `CustomUserManager`, soft-delete fields |
| `apps/accounts/forms.py` | `ProfileForm`, `AddressForm`, `LoginForm`, `DeleteAccountForm` |
| `apps/accounts/views.py` | Profile view, profile edit, soft-delete view |
| `apps/accounts/urls.py` | `/profile/`, `/profile/edit/`, `/profile/delete/` |
| `apps/accounts/adapters.py` | allauth social/account adapters and OAuth guards |
| `apps/accounts/management/commands/check_db.py` | `manage.py check_db` database smoke test |
| `apps/accounts/management/__init__.py` | Management package marker |
| `apps/accounts/management/commands/__init__.py` | Command package marker |

### 5.2 Templates and static files

| File | Purpose |
|---|---|
| `templates/account/login.html` | allauth login page; Google button + local fallback |
| `templates/accounts/profile.html` | Account overview, address, password link, danger zone |
| `templates/accounts/profile_edit.html` | Profile/address form layout |
| `templates/components/_delete_account_modal.html` | Typed `DELETE` confirmation modal |
| `static/js/profile.js` | External modal validation and cleanup |
| `templates/base.html` | Shared shell and role-aware sidebar |
| `templates/components/_form_field.html`, `_form_errors.html` | Shared form rendering |
| `templates/components/_messages.html` | Django messages / toasts |
| `templates/components/_brand.html`, `_avatar.html`, `_status_badge.html` | Shared identity UI |
| `static/css/variables.css`, `static/css/styles.css` | Design tokens and account/auth styles |

### 5.3 Settings/dependency touchpoints

| File | Purpose |
|---|---|
| `config/settings/base.py` | `AUTH_USER_MODEL`, allauth providers/backends, adapters, static config |
| `config/urls.py` | Mounts profile routes and allauth |
| `requirements.txt` | `django-allauth`, `PyJWT[crypto]`, Django |
| `revisions.md` | Approved `User.deleted_at` and related schema history |
| `SECURITY.md` | Application-level security and soft-delete rationale |

## 6. Known Limitations and Documentation Notes

1. **Local-signup comment mismatch.** `CustomAccountAdapter.is_open_for_signup`
   currently returns `True`, while its own docstring and older project comments
   say local signup is closed. Treat the code as authoritative during testing.
   If the product requires closed local signup, that is a documentation/behavior
   issue to review separately; it is not changed here.
2. **No Django-managed migrations for legacy models.** Do not run
   `makemigrations` expecting schema changes. The unmanaged models are mappings,
   not schema owners.
3. **No persistent address cleanup on soft delete.** `trigger_after_delete_user`
   is only relevant to hard deletes; the app intentionally soft-deletes.
4. **No account tests are checked into this repository.** Use `manage.py check`,
   `manage.py check_db`, and the manual OAuth/profile checks above.
5. **`.env` contains local credentials.** It is gitignored and excluded from the
   Docker build context. Never copy its secret values into documentation,
   tickets, or the report.
