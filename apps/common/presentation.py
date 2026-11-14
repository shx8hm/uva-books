# =============================================================================
# AI Citation
# Description: Presentation helpers that derive UI-only listing/transaction
#              statuses, condition tones, course labels and material labels
#              without changing the legacy schema.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-06;
#                  updated 2026-11-08 for Phase 4 listing presentation.
# Prompt Summary: "Derive listing/transaction statuses, conditions and course
#                  labels without adding database columns."
# =============================================================================

from django.core.exceptions import ObjectDoesNotExist

from apps.marketplace.models import Listing, Transaction


def material_label(material):
    """1. Book materials show their title; other material types stay readable."""
    try:
        return material.book.title
    except ObjectDoesNotExist:
        return f"{material.get_type_display()} #{material.material_id}"


def derive_listing_status(listing):
    """2. Derive the seller-facing status from existing columns only.

    - quantity == 0                  -> Sold
    - linked to a Proposed/Submitted -> Pending
    - otherwise                      -> Available

    Callers should prefetch `cart_listings__cart__transaction` so this does not
    issue a query per row (the admin/marketplace list views do exactly that).
    """
    if listing.quantity <= 0:
        return "Sold", "neutral"

    for cart_listing in listing.cart_listings.all():
        try:
            transaction = cart_listing.cart.transaction
        except ObjectDoesNotExist:
            continue

        if transaction.status in (
            Transaction.Status.PROPOSED,
            Transaction.Status.SUBMITTED,
        ):
            return "Pending", "warning"

    return "Available", "success"


# 3. Friendly labels for the five values stored in Transaction.status.
_TRANSACTION_STATUS_PRESENTATION = {
    Transaction.Status.PROPOSED: ("Pending", "warning"),
    Transaction.Status.SUBMITTED: ("Pending", "warning"),
    Transaction.Status.PAID: ("Completed", "success"),
    Transaction.Status.CANCELLED: ("Cancelled", "danger"),
    Transaction.Status.DELETED: ("Deleted", "neutral"),
}


def transaction_status(status):
    """4. Map a stored status string onto a label + pill tone."""
    return _TRANSACTION_STATUS_PRESENTATION.get(status, ("Unknown", "neutral"))


# 5. Listing condition is stored as a readable string, not a numeric code. Map
#    it to the existing status-pill tones for course-detail and marketplace UIs.
_CONDITION_TONE = {
    Listing.Condition.LIKE_NEW: "success",
    Listing.Condition.VERY_GOOD: "info",
    Listing.Condition.GOOD: "warning",
    Listing.Condition.FAIR: "neutral",
    Listing.Condition.POOR: "danger",
}


def condition_tone(condition):
    """5a. Return a Bootstrap status-pill tone for a Listing condition."""
    return _CONDITION_TONE.get(condition, "neutral")


def course_labels(material):
    """6. Human-readable course codes for a material's CourseMaterial rows.

    Callers should prefetch `material__course_materials__course__department` so
    this does not issue a query per listing card or CSV row.
    """
    return [
        f"{course_material.course.department.department_abbr} "
        f"{course_material.course.course_number}"
        for course_material in material.course_materials.all()
    ]
