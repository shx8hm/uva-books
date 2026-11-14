# =============================================================================
# AI Citation
# Description: Unmanaged marketplace model mappings, including the new
#              PlacedOrders per-seller payment ledger used by Orders Received.
# Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-14.
# Prompt Summary: "Phase 4 update: map the manually created PlacedOrders table
#                  as managed = False, with transaction/seller FKs, status
#                  choices and updated_at, ahead of the live schema checkpoint."
# =============================================================================
#
# apps/marketplace/models.py
# Created/updated: 2026-11-02
#
# LEGACY SCHEMA NOTICE
# Every model in this module is UNMANAGED (Meta.managed = False). These classes
# are read/write ORM mappings onto pre-existing MySQL tables on Google Cloud
# Platform. Django never issues DDL for them, so all schema changes belong in
# SQL; `db_table` values are pinned to the legacy names and must not change.
#
# 1. ENUM COLUMNS -> TextChoices. `listing_condition` and `status` are stored by
#    MySQL as their display strings ("Very Good", "Cancelled"), not as numeric
#    codes, so each choice value is the literal value already in the column.
#    max_length is kept at the introspected width (9) so the mapping is exact.
# 2. Cross-app references use string labels ("accounts.User", "catalog.Material")
#    to avoid importing models from sibling apps at module load time, which
#    would create circular-import problems during Django app loading.
# 3. Every ForeignKey has an explicit related_name. User is targeted by seller,
#    buyer and cart; Material by listing -- without explicit names Django would
#    generate clashing reverse accessors.
# 4. `on_delete=DO_NOTHING` is retained from inspectdb because deletes are
#    governed by MySQL constraints/triggers, not by Django.
# 5. `Cart.value` is the running total maintained by the `checkout_cart` stored
#    procedure. Treat it as read-only in application code and let the procedure
#    recompute it inside a transaction.atomic() block.
# =============================================================================

from django.db import models


class Listing(models.Model):
    class Condition(models.TextChoices):
        LIKE_NEW = 'Like New', 'Like New'
        VERY_GOOD = 'Very Good', 'Very Good'
        GOOD = 'Good', 'Good'
        FAIR = 'Fair', 'Fair'
        POOR = 'Poor', 'Poor'

    listing_id = models.AutoField(primary_key=True)
    seller = models.ForeignKey(
        'accounts.User',
        models.DO_NOTHING,
        related_name='listings',
    )
    material = models.ForeignKey(
        'catalog.Material',
        models.DO_NOTHING,
        related_name='listings',
    )
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    listing_date = models.DateField()
    description = models.TextField()
    quantity = models.IntegerField()
    listing_condition = models.CharField(max_length=9, choices=Condition.choices)

    class Meta:
        managed = False
        db_table = 'Listing'

    def __str__(self):
        return f'{self.material} ({self.get_listing_condition_display()})'


class Cart(models.Model):
    cart_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        'accounts.User',
        models.DO_NOTHING,
        related_name='carts',
    )
    last_updated = models.DateTimeField()
    value = models.DecimalField(max_digits=8, decimal_places=2)
    is_bought = models.BooleanField()

    class Meta:
        managed = False
        db_table = 'Cart'

    def __str__(self):
        return f'Cart #{self.cart_id} ({self.user})'


class CartListing(models.Model):
    pk = models.CompositePrimaryKey('cart_id', 'listing_id')
    cart = models.ForeignKey(
        Cart,
        models.DO_NOTHING,
        related_name='cart_listings',
    )
    listing = models.ForeignKey(
        Listing,
        models.DO_NOTHING,
        related_name='cart_listings',
    )
    quantity = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'CartListing'

    def __str__(self):
        return f'{self.quantity} x {self.listing}'


class Transaction(models.Model):
    class Status(models.TextChoices):
        PROPOSED = 'Proposed', 'Proposed'
        SUBMITTED = 'Submitted', 'Submitted'
        PAID = 'Paid', 'Paid'
        CANCELLED = 'Cancelled', 'Cancelled'
        DELETED = 'Deleted', 'Deleted'

    transaction_id = models.AutoField(primary_key=True)
    buyer = models.ForeignKey(
        'accounts.User',
        models.DO_NOTHING,
        related_name='transactions',
    )
    cart = models.OneToOneField(
        Cart,
        models.DO_NOTHING,
        related_name='transaction',
    )
    date_time = models.DateTimeField()
    price = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=9, choices=Status.choices)

    class Meta:
        managed = False
        db_table = 'Transaction'

    def __str__(self):
        return f'Transaction #{self.transaction_id} ({self.get_status_display()})'


class PlacedOrder(models.Model):
    """One seller's share of a checkout transaction.

    The checkout_cart stored procedure creates these rows; the application only
    reads them and flips order_status to Paid for the signed-in seller. The
    database trigger rolls a fully paid set up to Transaction.status='Paid'.
    """

    class OrderStatus(models.TextChoices):
        UNPAID = 'Unpaid', 'Unpaid'
        PAID = 'Paid', 'Paid'
        CANCELLED = 'Cancelled', 'Cancelled'

    placed_order_id = models.AutoField(primary_key=True)
    transaction = models.ForeignKey(
        Transaction,
        models.DO_NOTHING,
        db_column='transaction_id',
        related_name='placed_orders',
    )
    seller = models.ForeignKey(
        'accounts.User',
        models.DO_NOTHING,
        db_column='seller_id',
        related_name='placed_orders',
    )
    order_status = models.CharField(
        max_length=9,
        choices=OrderStatus.choices,
        default=OrderStatus.UNPAID,
    )
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'PlacedOrders'

    def __str__(self):
        return (
            f'PlacedOrder #{self.placed_order_id} '
            f'({self.get_order_status_display()})'
        )
