# =============================================================================
# AI Citation
# Description: Forms for the custom admin catalog management screens. The
#              MaterialForm spans the Material parent, its optional Book child
#              and the required CourseMaterial link rows.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06;
#                  updated 2026-11-07 for the required course selector.
# Prompt Summary: "Add a required, searchable Course multi-select to the admin
#                  Material form without changing the managed=False schema."
# =============================================================================

from datetime import date

from django import forms
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import transaction

from apps.catalog.models import (
    Book,
    Course,
    CourseMaterial,
    CourseName,
    Department,
    Material,
)
from apps.common.forms import BootstrapFormMixin


class CourseForm(BootstrapFormMixin, forms.ModelForm):
    """1. Course rows reference both a CourseName and a Department."""

    class Meta:
        model = Course
        fields = ["course_name", "department", "course_number"]
        labels = {
            "course_name": "Course name",
            "department": "Department",
            "course_number": "Course number",
        }
        widgets = {
            "course_number": forms.NumberInput(attrs={"placeholder": "4750", "min": "1"}),
        }

    def clean_course_number(self):
        # 1.1 Mirrors the chk_course_num CHECK constraint before MySQL sees it.
        number = self.cleaned_data.get("course_number")
        if number is None or number <= 0:
            raise ValidationError("Course number must be a positive whole number.")
        return number


class CourseNameForm(BootstrapFormMixin, forms.ModelForm):
    """2. CourseName is the 3NF lookup table for titles/descriptions/credits."""

    class Meta:
        model = CourseName
        fields = ["course_name", "description", "credits"]
        labels = {
            "course_name": "Course name",
            "description": "Description",
            "credits": "Credits",
        }
        widgets = {
            "course_name": forms.TextInput(attrs={"placeholder": "Database Systems"}),
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Short catalog description shown to students."}
            ),
            "credits": forms.NumberInput(attrs={"min": "0", "placeholder": "3"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 2.1 course_name is the primary key. Renaming it would cascade through
        #     Course rows, so the editor treats it as immutable.
        if self.instance.pk:
            self.fields["course_name"].disabled = True
            self.fields["course_name"].help_text = "Course names cannot be renamed after creation."
        self.fields["credits"].help_text = "Whole number of credits, for example 3."

    def clean_course_name(self):
        return (self.cleaned_data.get("course_name") or "").strip()

    def clean_credits(self):
        credits = self.cleaned_data.get("credits")
        if credits is None or credits < 0:
            raise ValidationError("Credits cannot be negative.")
        return credits


class DepartmentForm(BootstrapFormMixin, forms.ModelForm):
    """3. Departments supply the abbreviation shown on every course badge."""

    class Meta:
        model = Department
        fields = ["department_name", "department_abbr"]
        labels = {
            "department_name": "Department name",
            "department_abbr": "Abbreviation",
        }
        widgets = {
            "department_name": forms.TextInput(attrs={"placeholder": "Computer Science"}),
            "department_abbr": forms.TextInput(
                attrs={"placeholder": "CS", "maxlength": "10", "class": "form-control text-uppercase"}
            ),
        }

    def clean_department_name(self):
        return (self.cleaned_data.get("department_name") or "").strip()

    def clean_department_abbr(self):
        return (self.cleaned_data.get("department_abbr") or "").strip().upper()


class CourseChoiceField(forms.ModelMultipleChoiceField):
    """4. Course select labelled with department, number and title."""

    def label_from_instance(self, course):
        # 4.1 The default Course.__str__ is only "CS 1010"; admins need the title
        #     to disambiguate more than one hundred catalog rows in Select2.
        return (
            f"{course.department.department_abbr} {course.course_number} "
            f"— {course.course_name.course_name}"
        )


class MaterialForm(BootstrapFormMixin, forms.ModelForm):
    """5. Material is the parent entity; Book is an optional one-to-one child.

    The form edits the Material and Book rows; the view then synchronizes the
    required CourseMaterial link rows. `courses` is deliberately a form-only
    field: adding a ManyToManyField to Material would break managed = False.
    """

    title = forms.CharField(required=False, max_length=255, label="Book title")
    edition = forms.IntegerField(required=False, min_value=1, label="Edition")
    isbn = forms.CharField(required=False, max_length=13, label="ISBN")
    year_published = forms.IntegerField(
        required=False,
        min_value=0,
        max_value=date.today().year,
        label="Year published",
    )
    courses = CourseChoiceField(
        queryset=Course.objects.select_related(
            "department", "course_name"
        ).order_by("department__department_abbr", "course_number"),
        required=True,
        label="Required courses",
        help_text="Select at least one course that requires this material.",
        error_messages={
            "required": "Select at least one course that requires this material.",
        },
        widget=forms.SelectMultiple(
            attrs={
                "data-placeholder": "Select at least one course",
            }
        ),
    )

    class Meta:
        model = Material
        fields = ["type"]
        labels = {"type": "Material type"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 5.1 Populate the extra Book fields when editing an existing book.
        if self.instance.pk:
            self.fields["type"].disabled = True
            self.fields["type"].help_text = "The material type cannot be changed after creation."

            try:
                book = self.instance.book
            except ObjectDoesNotExist:
                book = None

            if book and not self.is_bound:
                self.initial.update(
                    {
                        "title": book.title,
                        "edition": book.edition,
                        "isbn": book.isbn,
                        "year_published": book.year_published,
                    }
                )

        # 5.2 Pre-select the existing CourseMaterial links on edit. The view
        #     synchronizes added/removed courses after the form saves.
        if self.instance.pk and not self.is_bound:
            self.initial["courses"] = list(
                CourseMaterial.objects.filter(material=self.instance).values_list(
                    "course_id", flat=True
                )
            )

        # 5.3 Help text makes the Book-only requirement explicit before submit.
        self.fields["title"].help_text = "Required for Book materials."
        self.fields["isbn"].help_text = "13 digits. Required for Book materials."
        self.fields["year_published"].help_text = "Required for Book materials; cannot be in the future."
        self.fields["edition"].help_text = "Optional positive number. Required only when the edition is known."
        self.fields["isbn"].widget.attrs.update({"inputmode": "numeric", "placeholder": "9781234567890"})
        self.fields["title"].widget.attrs.update({"placeholder": "Introduction to Algorithms"})
        self.fields["edition"].widget.attrs.update({"placeholder": "3"})
        self.fields["year_published"].widget.attrs.update({"placeholder": str(date.today().year)})

        # 5.4 Link the custom help/error text for screen readers and keep the
        #     course selector immediately after the material type.
        self.fields["courses"].widget.attrs.update(
            {
                "aria-describedby": "id_courses_help id_courses_error",
            }
        )
        self.order_fields(
            ["type", "courses", "title", "edition", "isbn", "year_published"]
        )

    def clean(self):
        cleaned_data = super().clean()

        # 4.3 A disabled field still resolves to the instance's current value.
        material_type = cleaned_data.get("type") or self.instance.type

        if material_type == Material.Type.BOOK:
            title = (cleaned_data.get("title") or "").strip()
            isbn = (cleaned_data.get("isbn") or "").strip()
            year = cleaned_data.get("year_published")

            if not title:
                self.add_error("title", "A title is required for book materials.")
            else:
                cleaned_data["title"] = title

            if not isbn:
                self.add_error("isbn", "An ISBN is required for book materials.")
            elif not (len(isbn) == 13 and isbn.isdigit()):
                self.add_error("isbn", "ISBN must be exactly 13 digits.")
            else:
                duplicates = Book.objects.filter(isbn=isbn)
                if self.instance.pk:
                    duplicates = duplicates.exclude(material_id=self.instance.pk)
                if duplicates.exists():
                    self.add_error("isbn", "A book with this ISBN already exists.")

            if year is None:
                self.add_error("year_published", "Year published is required for book materials.")
        else:
            # 4.4 Non-book materials never persist book-only values.
            for field_name in ("title", "edition", "isbn", "year_published"):
                cleaned_data[field_name] = None

        return cleaned_data

    @transaction.atomic
    def save(self, commit=True):
        material = super().save(commit=commit)

        if commit and material.type == Material.Type.BOOK:
            Book.objects.update_or_create(
                material=material,
                defaults={
                    "title": self.cleaned_data["title"],
                    "edition": self.cleaned_data["edition"],
                    "isbn": self.cleaned_data["isbn"],
                    "year_published": self.cleaned_data["year_published"],
                },
            )

        return material
