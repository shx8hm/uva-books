# =============================================================================
# AI Citation
# Description: Unmanaged ORM mappings for the catalog tables, including the
#              approved CatalogRequest table added on 2026-11-07.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-07.
# Prompt Summary: "Add the approved CatalogRequest model with managed=False and
#                  db_table='CatalogRequest' without changing any legacy table."
# =============================================================================

# =============================================================================
# apps/catalog/models.py
# Created/updated: 2026-11-02
#
# LEGACY SCHEMA NOTICE
# Every model in this module is UNMANAGED (Meta.managed = False). These classes
# are read/write ORM mappings onto pre-existing MySQL tables on Google Cloud
# Platform. Django never issues DDL for them, so all schema changes belong in
# SQL; `db_table` values are pinned to the legacy names and must not change.
#
# 1. ENUM COLUMNS -> TextChoices. The first element of each choice is the exact
#    string MySQL stores (e.g. "Very Good"), so existing rows still resolve and
#    `get_<field>_display()` works in templates. max_length is kept identical to
#    the introspected column width so the ORM never asks for a wider column.
# 2. Class order below follows dependency direction (Material -> Book -> Author
#    -> AuthorBook, Department -> CourseName -> Course -> CourseMaterial) so the
#    generated table mapping reads top-down without forward references.
# 3. `AuthorBook` and `CourseMaterial` are pure join tables. Their composite
#    primary keys use Django 5.2's CompositePrimaryKey, and each ForeignKey
#    carries a related_name because both sides of the join are reverse-accessed.
# 4. `CatalogRequest` was approved and applied on 2026-11-07. It stores
#    user-submitted requests for materials that are not yet in the catalog.
#    It is also unmanaged; the DDL is documented in revisions.md.
# =============================================================================

from django.db import models


class Material(models.Model):
    class Type(models.TextChoices):
        BOOK = 'Book', 'Book'
        TECHNOLOGY = 'Technology', 'Technology'
        OTHER = 'Other', 'Other'

    material_id = models.AutoField(primary_key=True)
    type = models.CharField(max_length=10, choices=Type.choices)

    class Meta:
        managed = False
        db_table = 'Material'

    def __str__(self):
        # 1. Material is the parent entity that Book extends; non-book rows have
        #    no title, so identify them by type + id without an extra query.
        return f'{self.get_type_display()} #{self.material_id}'


class Book(models.Model):
    material = models.OneToOneField(
        Material,
        models.DO_NOTHING,
        primary_key=True,
        related_name='book',
    )
    title = models.CharField(max_length=255)
    edition = models.IntegerField(blank=True, null=True)
    isbn = models.CharField(unique=True, max_length=13)
    year_published = models.SmallIntegerField()

    class Meta:
        managed = False
        db_table = 'Book'

    def __str__(self):
        return self.title


class Author(models.Model):
    class Gender(models.TextChoices):
        MALE = 'Male', 'Male'
        FEMALE = 'Female', 'Female'

    author_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    gender = models.CharField(max_length=6, choices=Gender.choices)
    birthdate = models.DateField()

    class Meta:
        managed = False
        db_table = 'Author'
        unique_together = (('first_name', 'last_name', 'gender', 'birthdate'),)

    def __str__(self):
        return f'{self.first_name} {self.last_name}'


class AuthorBook(models.Model):
    pk = models.CompositePrimaryKey('author_id', 'material_id')
    author = models.ForeignKey(
        Author,
        models.DO_NOTHING,
        related_name='author_books',
    )
    material = models.ForeignKey(
        Book,
        models.DO_NOTHING,
        related_name='author_books',
    )

    class Meta:
        managed = False
        db_table = 'AuthorBook'

    def __str__(self):
        return f'{self.author} - {self.material}'


class Department(models.Model):
    department_id = models.AutoField(primary_key=True)
    department_name = models.CharField(unique=True, max_length=50)
    department_abbr = models.CharField(unique=True, max_length=10)

    class Meta:
        managed = False
        db_table = 'Department'

    def __str__(self):
        return self.department_name


class CourseName(models.Model):
    course_name = models.CharField(primary_key=True, max_length=255)
    description = models.TextField(blank=True, null=True)
    credits = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'CourseName'

    def __str__(self):
        return self.course_name


class Course(models.Model):
    course_id = models.AutoField(primary_key=True)
    course_name = models.ForeignKey(
        CourseName,
        models.DO_NOTHING,
        db_column='course_name',
        related_name='courses',
    )
    department = models.ForeignKey(
        Department,
        models.DO_NOTHING,
        related_name='courses',
    )
    course_number = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'Course'
        unique_together = (('department', 'course_number'),)

    def __str__(self):
        # 1. Matches the registrar format users expect ("CS 4750"). The
        #    department is a FK, so select_related('department') in list views
        #    keeps this from triggering a query per row.
        return f'{self.department.department_abbr} {self.course_number}'


class CourseMaterial(models.Model):
    pk = models.CompositePrimaryKey('course_id', 'material_id')
    course = models.ForeignKey(
        Course,
        models.DO_NOTHING,
        related_name='course_materials',
    )
    material = models.ForeignKey(
        Material,
        models.DO_NOTHING,
        related_name='course_materials',
    )

    class Meta:
        managed = False
        db_table = 'CourseMaterial'

    def __str__(self):
        return f'{self.course} - {self.material}'


class CatalogRequest(models.Model):
    """A user's request that a new material be added to the catalog.

    Approved DDL (applied 2026-11-07). Admins review pending rows and stamp
    `reviewed_at` / `reviewed_by`; the row is never hard-deleted so the request
    history stays available for reporting.
    """

    class Status(models.TextChoices):
        PENDING = 'Pending', 'Pending'
        APPROVED = 'Approved', 'Approved'
        REJECTED = 'Rejected', 'Rejected'

    request_id = models.AutoField(primary_key=True)
    requester = models.ForeignKey(
        'accounts.User',
        models.DO_NOTHING,
        related_name='catalog_requests',
    )
    title = models.CharField(max_length=255)
    isbn = models.CharField(max_length=13, blank=True, null=True)
    note = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=8,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    reviewed_by = models.ForeignKey(
        'accounts.User',
        models.DO_NOTHING,
        db_column='reviewed_by',
        related_name='reviewed_catalog_requests',
        blank=True,
        null=True,
    )

    class Meta:
        managed = False
        db_table = 'CatalogRequest'

    def __str__(self):
        # 1. The title is what admins scan in the dashboard and moderation list.
        return f'{self.title} ({self.get_status_display()})'
