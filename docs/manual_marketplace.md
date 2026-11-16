<!--
AI Citation
Description: DevOps and debugging manual for the UVA Books marketplace app,
             covering listings, cart, checkout_cart, PlacedOrders payment
             tracking, buyer orders, seller Orders Received, CSV export, and
             the concurrency/trigger integration.
Source / AI Use: Generated with Claude Code (deepseek-flash[1m]) on 2026-11-15.
Prompt Summary: "Phase 7: document marketplace models/views/templates, checkout
                  and PlacedOrders trigger workflows, order search/filtering,
                  debugging checklists, and the complete file inventory."
-->

# Marketplace — DevOps & Debugging Manual

## 1. Scope

The marketplace app is the storefront and transaction engine. It owns:

- public landing and browse pages;
- seller listing CRUD and CSV export;
- listing detail and the Message Seller modal;
- cart management;
- the atomic checkout view that invokes the MySQL `checkout_cart` stored
  procedure;
- buyer order history/detail;
- seller Orders Received, including per-seller `PlacedOrders` payment state.

The app maps `Listing`, `Cart`, `CartListing`, `Transaction`, and `PlacedOrder`
with `managed = False`. It never creates or alters schema. The authoritative
schema is `docs/reference/schema.sql`, with the approved extensions in
`revisions.md` and the live PlacedOrders table/triggers described in
`docs/report_assets.md`.

## 2. Architecture Overview

### 2.1 Data model and relationships

1. **`Listing`** — a seller's copy of a material. Fields: seller FK, material
   FK, unit price, listing date, description, quantity, condition. There is
   **no `status` column**; the UI derives `Available`, `Pending`, or `Sold` from
   quantity and related `CartListing`/`Transaction` rows.
2. **`Cart`** — one buyer's cart. `last_updated` and `value` are maintained with
   care because MySQL triggers reject future timestamps and a CHECK constraint
   requires a non-negative value. `is_bought=False` plus no related
   `Transaction` defines an active cart.
3. **`CartListing`** — composite-PK line between a cart and a listing, with a
   positive quantity.
4. **`Transaction`** — one checkout result. Its `cart` is a OneToOneField, so a
   cart can produce only one transaction; `status` is `Proposed`, `Submitted`,
   `Paid`, `Cancelled`, or `Deleted`.
5. **`PlacedOrder`** — one seller's share of a transaction. The checkout
   procedure creates one row per `(transaction, seller)`; `order_status` is
   `Unpaid`, `Paid`, or `Cancelled`. The FKs use
   `db_column='transaction_id'` and `db_column='seller_id'`.

The database adds a unique key on `(transaction_id, seller_id)`, foreign keys
with `ON DELETE CASCADE`, and an `updated_at TIMESTAMP` with
`DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`. The Django mapping
reflects the columns without encoding those database constraints.

### 2.2 Views and helper layer

`apps/marketplace/views.py` is organized around these helpers:

- `_parse_price` — tolerate malformed price filters.
- `_cart_timestamp` — return `CURRENT_TIMESTAMP - INTERVAL 1 SECOND` for cart
  writes that must satisfy the “not in the future” triggers.
- `_active_cart_queryset` / `_get_active_cart` — select the cart where
  `is_bought=False` and no `Transaction` exists; optionally
  `select_for_update()`.
- `_recalculate_cart` — recompute `Cart.value` from line quantities/prices and
  write the timestamp through the database-side expression.
- `_order_queryset` — buyer transactions with cart/listing/seller prefetches.
- `_attach_order_display` — attach friendly status labels, first item, extra
  item count, and seller summary.
- `_my_listings_data` — derive statuses and apply the seller's status/sort
  filters.

### 2.3 URL map

| URL | View/class | Auth | Purpose |
|---|---|---|---|
| `/` | `home` | Public | Landing page |
| `/listings/browse/` | `BrowseListView` | Public | Filtered listing grid; excludes own listings |
| `/listings/my/` | `MyListingsView` | Login | Seller listings table |
| `/listings/my/export/` | `my_listings_csv` | Login | Filtered listing CSV |
| `/listings/create/` | `ListingCreateView` | Login | New listing |
| `/listings/<pk>/edit/` | `ListingUpdateView` | Login | Edit own listing |
| `/listings/<pk>/delete/` | `ListingDeleteView` | Login | Delete own listing |
| `/listings/<pk>/message/` | `listing_message` | Login + POST | Start conversation from modal |
| `/listings/<pk>/` | `listing_detail` | Public | Detail and contextual actions |
| `/cart/` | `cart_view` | Login | Active cart |
| `/cart/add/<listing_id>/` | `cart_add` | Login + POST | Add one copy |
| `/cart/remove/<listing_id>/` | `cart_remove` | Login + POST | Remove line |
| `/checkout/` | `checkout` | Login + POST | Atomic checkout |
| `/orders/` | `OrderListView` | Login | Buyer order table |
| `/orders/<pk>/` | `OrderDetailView` | Login | Buyer order detail |
| `/sales/` | `SellerSalesView` | Login | Seller Orders Received |
| `/sales/mark-paid/<placed_order_id>/` | `mark_placed_order_paid` | Login + POST | Confirm seller share |
| `/sales/mark-unpaid/<placed_order_id>/` | `mark_placed_order_unpaid` | Login + POST | Reverse seller share |

### 2.4 Templates, presentation, and JavaScript

Marketplace pages extend `templates/base.html`. Marketplace-specific templates
are listed in section 5. Shared components include
`components/_status_badge.html`, `_pagination.html`, `_empty_state.html`,
`_material_label.html`, `_course_badges.html`, `_filter_bar.html`, and
`_listing_card.html`.

`static/js/listing_form.js` initializes Select2 for the listing material
selector, with a graceful fallback to the native select. The listing-detail
Message Seller modal is driven by the shared external `static/js/chat.js`; no
inline JavaScript is used. `static/css/variables.css` owns design tokens and
`static/css/styles.css` contains marketplace layouts, cards, tables, and the
chat styles.

## 3. Key Workflows

### 3.1 Browse, filter, sort, and pagination

1. `BrowseListView` starts from `Listing.objects.filter(quantity__gt=0, ...)`
   and excludes inactive/deleted sellers.
2. Authenticated users exclude their own listings; anonymous visitors see all
   active sellers' available listings.
3. `q` searches book title, course name, and department abbreviation; condition
   checkboxes filter `listing_condition`; numeric min/max price filters are
   parsed safely.
4. Department selection filters the course relationship; `.distinct()` prevents
   duplicate rows from the course join.
5. Sort choices are newest, oldest, price ascending, and price descending.
6. `ListView` paginates at 12; the pagination component preserves all GET
   parameters.
7. Empty results use the shared empty state.

### 3.2 My Listings, derived status, and CSV

1. `_my_listings_data` prefetches each listing's cart/transaction relationships
   and course links.
2. `derive_listing_status` returns:
   - `Sold` when quantity <= 0;
   - `Pending` when a related transaction is `Proposed` or `Submitted`;
   - `Available` otherwise.
3. The seller's selected `status` and `sort` are normalized against allowlists;
   invalid values revert to all/newest.
4. `MyListingsView` paginates at 20. `my_listings_csv` calls the same helper and
   writes a UTF-8-BOM CSV with a `Content-Disposition` attachment header.

### 3.3 Listing create/edit/delete and detail

1. `ListingCreateView` sets `seller` and `listing_date` from the server, never
   from POST. `ListingForm` validates affordable/positive price, non-negative
   quantity, condition, material, and description.
2. `ListingUpdateView`/`ListingDeleteView` restrict the queryset to
   `seller=request.user`; another seller cannot edit/delete the row.
3. `ListingDeleteView` catches `IntegrityError`. A listing referenced by a cart
   or transaction cannot be deleted; the user receives a message and remains on
   My Listings.
4. `listing_detail` derives status and availability, hides inactive sellers from
   the public, and renders one of three action contexts:
   - admin: **Manage Listings**;
   - owner: Edit/Delete and possibly View Sales;
   - buyer: Add to Cart, disabled purchase state, Message Seller.
5. The detail page has no image column; the cover area and thumbnails are
   explicit placeholders because the legacy schema has no image fields.

### 3.4 Cart add/remove and the timestamp trigger

1. `cart_add` is login- and POST-only. It locks the listing with
   `select_for_update()`, rejects own listings, sold-out rows, inactive sellers,
   and listings that are no longer `Available`.
2. It locks or creates the active cart. A new cart is created with
   `_cart_timestamp()` (database time minus one second) to satisfy
   `trg_cart_last_updated_insert`.
3. A matching `CartListing` is incremented only if it stays within available
   quantity; otherwise the user sees “Only N copies available.”
4. `_recalculate_cart` aggregates line totals and writes the new value plus the
   DB-side timestamp; the update satisfies the corresponding trigger.
5. `cart_remove` is atomic, locks the cart, deletes the line, and recalculates.
6. `cart_view` shows $0.00 fees/tax because the legacy `Cart`/`Transaction`
   schema has no fee or tax columns. Those are display placeholders, not silent
   business logic.

### 3.5 Checkout and the `checkout_cart` stored procedure

The checkout view is the critical transaction boundary. It is login- and
POST-only and runs inside `transaction.atomic()`:

1. Lock the active cart (`select_for_update`) using the active-cart definition:
   `is_bought=False` and no `Transaction`.
2. Read all `CartListing` rows. An empty cart redirects with an error.
3. Lock every affected `Listing` row with `select_for_update()` and
   `select_related("seller")`.
4. While the rows are locked, re-check:
   - the listing still exists and has enough quantity;
   - the seller is active and not soft-deleted.
5. Call the database procedure:
   `cursor.callproc("checkout_cart", [cart.pk, user.pk])`, then drain every
   result set with `cursor.nextset()`.
6. Query the newly created `Transaction` for the cart. The procedure is the
   owner of inventory, transaction creation, and `PlacedOrders` creation; the
   Python view does not loop over sellers or insert `PlacedOrder` rows.
7. On success, flash a message using the friendly transaction status label and
   redirect to `/orders/`.
8. Any `DatabaseError` is caught outside the atomic block, reported to the user,
   and redirected to the cart. A failure must roll back entirely.

**Observed database contract** (confirmed against the live procedure and
integration tests; the procedure body is database-owned and not checked into
this repository):

- Creates a `Transaction` with status `Submitted`;
- creates one `PlacedOrders` row per seller in the cart, initially `Unpaid`;
- marks the cart `is_bought=True`;
- decrements the affected listing quantities;
- leaves the cart value/inventory bookkeeping to the database transaction.

### 3.6 PlacedOrders, seller payment, and trigger state machine

1. Checkout produces one `PlacedOrder` per `(transaction, seller)`.
2. `SellerSalesView` filters `PlacedOrder` by `seller=request.user` and parent
   `Transaction` status `Submitted`/`Paid`. It joins the transaction buyer/cart,
   prefetches the cart lines, and filters the visible items down to the current
   seller.
3. Each seller row displays its own total and the parent order total when they
   differ.
4. **Mark as Paid:** `mark_placed_order_paid` is seller-scoped and POST-only. It
   changes only `order_status` to `Paid` with `update_fields`; the
   `trigger_update_transaction_to_paid` trigger promotes the parent transaction
   to `Paid` only when every related `PlacedOrder` is `Paid`.
5. **Mark as Unpaid:** `mark_placed_order_unpaid` is seller-scoped and POST-only.
   It changes only `order_status` to `Unpaid`; the
   `trigger_mark_transaction_as_unpaid` trigger reverts a parent `Paid`
   transaction to `Submitted`. If the parent was already `Submitted`, it stays
   `Submitted`.
6. A partial payment is therefore visible to the seller as `Paid`, while the
   buyer's transaction remains `Submitted`/Pending until all sellers confirm.
7. The seller page is a responsive table with search by order ID, buyer name
   tokens, or the seller's book titles; the payment-status filter is All,
   Unpaid, or Paid. Pagination is 10 rows and preserves the query string.
8. The seller page's Mark as Paid/Mark as Unpaid controls are POST forms with
   CSRF tokens inside the table rows; Message Buyer uses the messaging
   conversation URL for the buyer.

### 3.7 Buyer orders, status labels, and search

1. `OrderListView` filters `Transaction` by `buyer=request.user`.
2. `q` searches an exact numeric order ID or book titles in the transaction's
   cart lines; `.distinct()` prevents duplicate join rows.
3. Status tabs and the shared status dropdown filter
   All/Pending/Completed/Cancelled. Tab counts are computed from the
   search-filtered base queryset.
4. Statuses are friendly labels, not schema values:
   - `Proposed`/`Submitted` → **Pending**;
   - `Paid` → **Completed**;
   - `Cancelled` → **Cancelled**.
5. Pagination is 10 rows; tabs preserve `q`, and the pagination component
   preserves both `q` and `status`.
6. `OrderDetailView` restricts transactions to the signed-in buyer and shows the
   line items, per-line totals, and friendly status.
7. The buyer sees Pending while a multi-seller order is partially paid and
   Completed only after the `trigger_update_transaction_to_paid` trigger fires.

## 4. Debugging Checklist

### 4.1 Checkout raises a `DatabaseError` or shows a raw SQL message

1. **Symptom:** The cart page shows “Checkout could not be completed: ...”.
2. **Likely causes:** `checkout_cart` is missing or not executable; a trigger
   rejects an update; a cart/listing/transaction constraint fails; the DB user
   lacks procedure privileges; inventory changed after the pre-check.
3. **Fix:** Confirm the procedure exists (`SHOW PROCEDURE STATUS`) and that
   `django-app-user` can execute it. Run the checkout in a transaction against
   test data and inspect the MySQL error. Do not retry by adding Python inserts
   or loops; the procedure owns the operation. Note that the current view embeds
   the raw exception text in the user message; that is useful in development but
   should be logged rather than exposed in a production-facing error.

### 4.2 Cart writes fail with “Last updated cannot be in the future”

1. **Symptom:** Adding/removing/creating a cart triggers the
   `trg_cart_last_updated_*` error.
2. **Cause:** Application server time is ahead of the MySQL server, or the
   timestamp was written as `timezone.now()` in the same transaction.
3. **Fix:** Use `_cart_timestamp()` / `RawSQL("CURRENT_TIMESTAMP - INTERVAL 1
   SECOND", [])` for cart writes; do not substitute Python wall-clock time.

### 4.3 Checkout succeeds but the seller sees no order

1. **Symptom:** The buyer has an order, but `/sales/` is empty for a seller.
2. **Causes:** No `PlacedOrder` row; the parent status is not Submitted/Paid
   (e.g., still Proposed or Cancelled); the seller filter is wrong; the login is
   the wrong seller.
3. **Fix:** Query `PlacedOrder.objects.filter(transaction_id=..., seller_id=...)`
   and the parent `Transaction.status`; verify the procedure created rows on
   checkout. Do not add a Python seller-insert loop; fix the procedure or data
   contract instead.

### 4.4 Mark as Paid/Unpaid returns 404

1. **Symptom:** A seller clicks the button and gets a 404.
2. **Causes:** The `PlacedOrder` belongs to another seller; the parent
   transaction is not Submitted/Paid; the placed-order ID is stale; the URL was
   mistyped.
3. **Fix:** Confirm `seller=request.user` and the parent status. The endpoints
   deliberately require both. Use the exact `placed_order_id` from the table.

### 4.5 Parent transaction does not change after Mark as Paid

1. **Symptom:** A seller becomes Paid but `Transaction.status` remains Submitted.
2. **Cause:** Other sellers' `PlacedOrder` rows are still not Paid — this is the
   intended multi-seller behavior; or the trigger is missing/broken.
3. **Fix:** Check all `PlacedOrders` for the transaction. If all are Paid, verify
   `trigger_update_transaction_to_paid` exists and its AFTER UPDATE condition is
   `NEW.order_status = 'Paid' AND OLD.order_status != 'Paid'`. Do not update the
   parent from Python.

### 4.6 Mark as Unpaid does not revert the parent

1. **Symptom:** The seller row becomes Unpaid but the buyer's order stays Paid.
2. **Causes:** The parent was already Submitted; the trigger is missing; the
   update did not actually change `OLD.order_status` (already Unpaid); the
   parent status was not Paid.
3. **Fix:** Confirm the trigger `trigger_mark_transaction_as_unpaid` exists and
   the parent was Paid before the reversal. If the parent was Submitted, staying
   Submitted is correct.

### 4.7 Buyer order status is stale after seller confirmation

1. **Symptom:** The seller has paid/unpaid, but the buyer page still displays the
   old badge until a refresh.
2. **Cause:** The trigger changes `Transaction.status` server-side; the buyer
   page is not live-updating.
3. **Fix:** Refresh the buyer order page. The label mapping is in
   `apps/common/presentation.py`; no schema change is needed. Do not add a
   `PlacedOrder` status column to `Transaction`.

### 4.8 Listing status looks wrong or a sold-out listing still appears

1. **Symptom:** My Listings shows Available when it should be Pending/Sold.
2. **Causes:** No `Listing.status` column exists; quantity is the source of
   truth, and pending transactions are derived from linked cart/transaction
   rows. Prefetch data may be stale after a checkout.
3. **Fix:** Check quantity, linked `CartListing`/`Cart`/`Transaction` statuses,
   and the derived helper. Never add a `Listing.status` column.

### 4.9 `IntegrityError` when deleting a listing/material

1. **Symptom:** Delete redirects with an error message.
2. **Causes:** A cart/transaction references the listing; a listing references a
   material; MySQL uses NO ACTION on the relevant FK.
3. **Fix:** Remove or reassign dependent rows through supported CRUD. Listing
   delete catches the error and leaves the row intact. Material deletion is
   intentionally blocked while listings exist.

### 4.10 CSV export is empty or missing filters

1. **Symptom:** The downloaded listing CSV has unexpected rows.
2. **Causes:** `my_listings_csv` uses `_my_listings_data`; malformed status/sort
   values are normalized; the link must preserve the query string.
3. **Fix:** Confirm the link uses `{% querystring %}` and the view uses the same
   helper as the table. The CSV writes a UTF-8 BOM; check the encoding if Excel
   displays odd characters.

### 4.11 Order search/filter pagination drops parameters

1. **Symptom:** Moving to page 2 loses `q` or `status`.
2. **Cause:** A pagination link or tab link was hand-built without the current
   query string.
3. **Fix:** Use the shared `components/_pagination.html` (`{% querystring %}`)
   and keep `q` in the tab links. The current tabs explicitly carry
   `search_query`.

### 4.12 Static styling or JS is missing in production

1. **Symptom:** Cards/tables render without CSS, or the chat/listing scripts do
   not run.
2. **Causes:** `collectstatic` did not run; WhiteNoise is not in the middleware
   chain; `STATICFILES_DIRS` is wrong; a page-specific script was placed outside
   `static/`.
3. **Fix:** Confirm `WhiteNoiseMiddleware` appears after
   `SecurityMiddleware`, run `collectstatic --noinput --settings=config.settings.prod`,
   and verify `STATIC_ROOT`/`STATICFILES_DIRS`. Do not inline scripts/styles.

### 4.13 Admin cancels a transaction but inventory is not restored

1. **Symptom:** A cancelled pending order does not put copies back on the
   listing.
2. **Cause:** `adminpanel.transaction_cancel` only changes
   `Transaction.status`; the checkout procedure owns inventory and the admin
   view intentionally does not write `Listing.quantity`.
3. **Status:** Known limitation/operational behavior. Do not manually adjust
   inventory in the admin view without a separate approved design. Document the
   cancellation in the process and use the procedure/data policy for restocking.

### 4.14 Checkout view/order flow shows a `select_for_update` error

1. **Symptom:** MySQL raises “FOR UPDATE cannot be used...” or lock-wait timeouts.
2. **Causes:** `select_for_update()` was called outside `transaction.atomic()`;
   a long-running transaction holds locks; a non-InnoDB table is involved.
3. **Fix:** Keep all locking inside `transaction.atomic()`, keep the transaction
   short, and verify the legacy tables use InnoDB. Do not catch and continue
   inside the atomic block after a database error; let it roll back.

## 5. File Inventory

### 5.1 Application source

| File | Purpose |
|---|---|
| `apps/marketplace/__init__.py` | Package marker |
| `apps/marketplace/apps.py` | `MarketplaceConfig` registration |
| `apps/marketplace/models.py` | Listing, Cart, CartListing, Transaction, PlacedOrder |
| `apps/marketplace/forms.py` | `ListingForm`, searchable `MaterialChoiceField` |
| `apps/marketplace/views.py` | Browse/listing/cart/checkout/orders/seller payment views and helpers |
| `apps/marketplace/urls.py` | Marketplace routes listed in section 2.3 |

### 5.2 Marketplace templates

| File | Purpose |
|---|---|
| `templates/marketplace/home.html` | Public landing page |
| `templates/marketplace/browse_listings.html` | Browse grid/filter/sort/pagination |
| `templates/marketplace/my_listings.html` | Seller listing table + CSV/filter/sort |
| `templates/marketplace/listing_form.html` | Create/edit listing + material Select2 |
| `templates/marketplace/listing_detail.html` | Listing detail and role-aware actions |
| `templates/marketplace/listing_confirm_delete.html` | Delete confirmation |
| `templates/marketplace/cart.html` | Cart summary and checkout action |
| `templates/marketplace/orders.html` | Buyer order search/status tabs/table |
| `templates/marketplace/order_detail.html` | Buyer line-item detail |
| `templates/marketplace/seller_sales.html` | Seller Orders Received search/filter/table |
| `templates/marketplace/_cart_item.html` | One cart line item |
| `templates/marketplace/_message_seller_modal.html` | Message Seller modal |
| `templates/marketplace/_my_listing_row.html` | My Listings row |
| `templates/marketplace/_order_row.html` | Buyer order row |
| `templates/marketplace/_seller_sale_row.html` | Seller paid/unpaid/action table row |

### 5.3 Shared components/static/config

| File | Purpose |
|---|---|
| `templates/components/_filter_bar.html` | Shared search/status filter bar |
| `templates/components/_listing_card.html` | Browse listing card |
| `templates/components/_status_badge.html` | Status/condition pills |
| `templates/components/_pagination.html` | Bootstrap pagination preserving GET |
| `templates/components/_empty_state.html` | Friendly zero-result state |
| `templates/components/_material_label.html`, `_course_badges.html` | Material/course labels |
| `templates/base.html` | Global shell, sidebars, external scripts |
| `templates/includes/user_sidebar.html` | Buyer/seller navigation |
| `templates/includes/admin_sidebar.html` | Admin navigation/Orders Received link |
| `static/js/listing_form.js` | Select2 material search |
| `static/js/chat.js` | Shared AJAX chat/list modal controller |
| `static/js/base.js` | Sidebar/submit-spinner behavior |
| `static/css/variables.css`, `static/css/styles.css` | Design tokens and marketplace/chat styling |
| `apps/common/presentation.py` | Derived status/condition/material helpers |
| `apps/messaging/forms.py`, `models.py` | Shared message form and modal conversation |
| `config/urls.py`, `config/settings/*.py` | Mounting/static/database settings |
| `docs/reference/schema.sql`, `revisions.md` | Schema truth and approved DDL record |

## 6. Known Limitations and Documentation Notes

1. **No `Listing.status` column.** Status is derived; this is contractual.
2. **No image columns** on Listing/Book. The detail media is a placeholder.
3. **No fee/tax columns** in Cart/Transaction. The cart displays `$0.00`; do
   not add fake calculations without an approved schema.
4. **PlacedOrders procedure/trigger ownership.** `checkout_cart` and the two
   payment triggers are database objects, not files in the repository. The
   runtime DB user cannot expose the procedure definition through
   `information_schema.ROUTINES`; use the GCP console/DBA for the body.
5. **Admin cancellation does not restock inventory.** This is an explicit
   limitation; see 4.13.
6. **Order status is eventually reflected on the buyer page.** It is not
   live-updated by the seller's POST; a browser refresh shows the trigger result.
7. **No checked-in test suite** for the marketplace; use the workflow checks in
   this manual and the management test commands described in `report_assets.md`.
