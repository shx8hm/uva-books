# =============================================================================
# AI Citation
# Description: Auth User and Address mappings plus the approved `deleted_at`
#              soft-delete marker added to the legacy User table on 2026-11-07.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-07.
# Prompt Summary: "Add User.deleted_at and document the soft-delete pattern;
#                  never hard-delete a User row."
# =============================================================================

# =============================================================================
# apps/accounts/models.py
# Created/updated: 2026-11-02
#
# LEGACY SCHEMA NOTICE
# Every model in this module is UNMANAGED (Meta.managed = False). These classes
# are read/write ORM mappings onto tables that already exist in the MySQL
# instance hosted on Google Cloud Platform. Django will never CREATE, ALTER or
# DROP these tables, so schema changes must be applied with SQL, never with
# `makemigrations`/`migrate`. `db_table` is pinned to the exact legacy name.
#
# 1. The `User` class below IS the project's auth user: it subclasses
#    AbstractUser and is wired in through AUTH_USER_MODEL = 'accounts.User'.
#    It maps the legacy `User` table, which owns marketplace data (addresses,
#    listings, etc.) and also holds the auth columns (password, last_login,
#    is_staff, is_superuser, is_active, date_joined).
# 2. `is_admin` is a MySQL TINYINT flag (0/1). BooleanField converts it to a
#    Python bool so `if user.is_admin:` behaves correctly instead of treating
#    the string "0" as truthy.
# 3. `on_delete=DO_NOTHING` is retained from inspectdb: referential actions are
#    enforced inside MySQL (including `trigger_after_delete_user`), so Django
#    must not try to replicate cascade behaviour at the ORM layer. The one
#    exception is `address` (PROTECT), where an app-level guard gives a clearer
#    error than MySQL's NO ACTION constraint.
# 4. `groups` and `user_permissions` are inherited from PermissionsMixin and
#    need the Django-managed join tables `User_groups` and
#    `User_user_permissions`, which do not exist in the legacy schema. Create
#    them once with `python manage.py migrate --run-syncdb`; the unmanaged
#    tables (15 legacy tables + CatalogRequest) are skipped.
# 5. `deleted_at` was approved and applied on 2026-11-07. Account deletion is a
#    SOFT delete: set `deleted_at` and `is_active = False`, never call
#    `user.delete()`. This preserves transaction and message history for other
#    users while Django's ModelBackend rejects the inactive account. All auth
#    surfaces (including the Google OAuth adapter) must also reject a non-null
#    `deleted_at`. The DDL is recorded in revisions.md.
# =============================================================================

from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models


class UserQuerySet(models.QuerySet):
    """0. Soft-delete-aware base queryset.

    The default manager intentionally returns every row so administrators can
    see deleted accounts. Marketplace and other public-facing queries should
    use `User.objects.active()` to exclude inactive or soft-deleted sellers.
    """

    def active(self):
        return self.filter(is_active=True, deleted_at__isnull=True)

    def deleted(self):
        return self.filter(deleted_at__isnull=False)


# 11/04 12:54 (Wed.) For the 'python manage.py createsuperuser' command to work automatically
# auto-create a dummy address if one isn't provided. (non-null per schema)
class CustomUserManager(DjangoUserManager.from_queryset(UserQuerySet)):
    """Custom manager that auto-creates an Address if one isn't provided."""
    def _create_user(self, username, email, password, **extra_fields):
        if not extra_fields.get('address'):
            # 1. Create a placeholder address on the fly
            address = Address.objects.create(
                address_line_1="Update your address",
                address_line_2="",
                city="Charlottesville",
                state="VA",
                zip="22904",
                country="USA"
            )
            extra_fields['address'] = address
        
        # 2. Fallback for phone number if missing
        if not extra_fields.get('phone_number'):
            extra_fields['phone_number'] = "000-000-0000"

        return super()._create_user(username, email, password, **extra_fields)


class Address(models.Model):
    address_id = models.AutoField(primary_key=True)
    address_line_1 = models.CharField(max_length=255)
    address_line_2 = models.CharField(max_length=255, blank=True, default='')
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2)
    zip = models.CharField(max_length=10)
    country = models.CharField(max_length=3)

    class Meta:
        managed = False
        db_table = 'Address'
        unique_together = (('address_line_1', 'address_line_2', 'city', 'state', 'zip', 'country'),)

    def __str__(self):
        # 1. A single-line label is enough to disambiguate addresses in selects
        #    and the admin; line 2 is usually an apartment/unit suffix.
        return f'{self.address_line_1}, {self.city}, {self.state} {self.zip}'


class User(AbstractUser):
    """
    Maps to the pre-existing `User` table, inheriting from AbstractUser
    to serve as the primary authentication model.
    """
    # 0. Auto-add an address if one isn't provided
    objects = CustomUserManager()

    # 1. Override primary key to match legacy DB
    user_id = models.AutoField(primary_key=True)

    # 2. Override inherited fields to match legacy DB constraints
    username = models.CharField(unique=True, max_length=50)
    email = models.EmailField(unique=True, max_length=255, blank=False)
    first_name = models.CharField(max_length=50, blank=False)
    last_name = models.CharField(max_length=50, blank=False)

    # 3. Custom legacy fields
    phone_number = models.CharField(max_length=15)
    address = models.ForeignKey(
        Address,
        on_delete=models.PROTECT, # PROTECT (gives clear error message) is better than DO_NOTHING at the app level
        db_column='address_id', 
        related_name='users',
    )
    is_admin = models.BooleanField(default=False)

    # 4. Soft-delete marker. A non-null value means the account was deleted by
    #    its owner or an administrator; the row is retained for FK integrity.
    deleted_at = models.DateTimeField(blank=True, null=True)

    # 5. Tell Django how to handle superusers and logins
    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email", "phone_number"]

    class Meta:
        managed = False
        db_table = 'User'

    def __str__(self):
        return self.username
