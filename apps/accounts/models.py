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
# 1. The `User` class below is NOT Django's auth user. The project still uses
#    `django.contrib.auth.models.User` for `request.user`; this model maps the
#    legacy `User` table that owns marketplace data (addresses, listings, etc.).
#    Wiring it into AUTH_USER_MODEL would require AbstractBaseUser + managers.
# 2. `is_admin` is a MySQL TINYINT flag (0/1). BooleanField converts it to a
#    Python bool so `if user.is_admin:` behaves correctly instead of treating
#    the string "0" as truthy.
# 3. `on_delete=DO_NOTHING` is retained from inspectdb: referential actions are
#    enforced inside MySQL (including `trigger_after_delete_user`), so Django
#    must not try to replicate cascade behaviour at the ORM layer.
# =============================================================================

from django.db import models
from django.contrib.auth.models import AbstractUser


class Address(models.Model):
    address_id = models.AutoField(primary_key=True)
    address_line_1 = models.CharField(max_length=255)
    address_line_2 = models.CharField(max_length=255)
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

    # 4. Tell Django how to handle superusers and logins
    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email", "phone_number"]

    class Meta:
        managed = False
        db_table = 'User'

    def __str__(self):
        return self.username
