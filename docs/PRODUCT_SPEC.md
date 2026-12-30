# Pump Stream — Product & Development Specification

**Tagline:** PROMOTION. VISIBILITY. EXPOSURE.  
**Category:** Pump.fun Promotional Services  
**Purpose:** Telegram-based customer order intake, package catalogue, invoicing, customer accounts, and administration.

## 1. Product boundary

Pump Stream is an order-management and invoicing platform. It does not execute promotional work, publish Takes or Callouts, run livestreams, monitor Solana transactions, or automatically verify or confirm payments. Administrators manually confirm payments and handle all promotional fulfilment.

## 2. Brand system

- Direction: Broadcast & Media; abstract broadcast-symbol identity.
- Colours: midnight navy `#0B1424`, electric blue `#1769D2`, cyan `#38CFFF`, silver `#BFC9D6`, white `#FFFFFF`.
- Typography: Space Grotesk Bold headings; Inter body.
- Voice: professional, confident, concise; no exaggerated performance claims.
- Logo variants: primary, symbol-only, monochrome.
- Branded stickers are selective: welcome, order received, invoice generated, thank you.

## 3. Confirmed services and packages

### Takes Video Promotion
**Standard — 3 SOL**
- 30-second animated video.
- Five promotional posts in total.
- One post every two hours.

No Premium package is approved. Do not publish or activate any proposed Premium package until its price and inclusions are explicitly approved.

### Pump.fun Callouts
| Quantity | Price |
|---:|---:|
| 20 | 1.5 SOL |
| 50 | 3 SOL |
| 100 | 5.5 SOL |
| 150 | 10 SOL |
| 200 | 15 SOL |

### Pump.fun Livestream
| Duration | Price |
|---:|---:|
| 3 hours | 2.5 SOL |
| 6 hours | 5 SOL |
| 12 hours | 8 SOL |
| 24 hours | 12 SOL |

## 4. Customer experience

Main navigation:
- Place an Order
- My Orders
- Our Services
- My Account
- Admin Support
- Announcements
- FAQ
- Documents

Service pages should contain a branded banner, introduction, service explanation, deliverables, realistic customer advantages, packages/prices, comparison, requirements, FAQ, and Select Package action.

### Order flow
New customer: select service → package → enter project details → review → confirm → invoice.

Returning customer: select service → saved project (if available) → package → confirm/update details → review → invoice.

Collect project name, ticker, Pump.fun URL, contact details, and service-specific instructions. Takes orders should also allow video concepts and supporting media. Callouts should collect the preferred message. Livestream orders should collect livestream preferences.

Planned UX features: draft saving/resuming, URL validation, duplicate-order warning, unique order references, and historical snapshots of package name/price/inclusions.

## 5. Customer accounts

Create accounts from Telegram identity; no separate password. Planned capabilities: profile, saved project profiles, order history, invoice history, status timeline, notification preferences, and project management. Customers must only access their own records.

Multiple saved projects are proposed but not yet confirmed.

## 6. Invoices and manual payments

Invoices must show Pump Stream branding, invoice number, order reference, customer/project details, service/package, total SOL, configured payment wallet, instructions, issue date, and payment status.

Manual process: invoice issued → customer follows payment instructions → customer can contact admin → admin manually checks and marks payment confirmed → customer is notified.

No on-chain automation or transaction monitoring. Wallet address is configurable and must never be hard-coded in source. Do not tell customers that a payment is automatically verified.

## 7. Status model

Keep payment and order status separate.

Payment:
- Awaiting Payment
- Payment Under Review
- Payment Confirmed

Order:
- Order Recorded
- Awaiting Confirmation
- Ready for Admin Handling
- In Progress
- Completed
- Cancelled

Administrators update statuses. Payment confirmation must not imply fulfilment has started.

## 8. Support

Direct Telegram administrator contact, not a ticketing system. Support topics: order enquiries, invoice assistance, payment questions, package information, general enquiries. The official support username must be configurable.

## 9. Admin Content Studio

Administrators manage customer-facing content without code changes:
- Welcome screen and service descriptions
- Service images and banners
- Package names, prices, inclusions, availability
- FAQ
- PDF documents
- Announcements
- Support contact and payment instructions

Support edit, preview, publish, unpublish, document replacement, and content-change attribution. Admins edit and publish; no separate approval workflow is required.

## 10. Admin operations

Dashboard: order totals, payment states, order states, recent activity.

Orders: search by reference/customer/token; filter by service/package/date/status; inspect project details; manually update payment/order status; add internal notes; request more information; notify customer.

Customers: profiles, order history, saved project details, access controls.

Packages: edit future pricing/inclusions, enable/disable, mark available/unavailable/hidden/discontinued. Historical order and invoice snapshots must not change.

Other: invoice management, settings, broadcasts, CSV exports, reports based on manually confirmed payments, activity logs.

Proposed roles: Owner, Manager, Support Agent. Final role model pending.

## 11. Notifications

Planned: new order alerts to admins, invoice issuance, payment updates, order updates, requests for additional information, and official announcements. Customer notification preferences remain pending.

## 12. Technical foundation

Existing repository: https://github.com/spanda6z/pump-stream-plus

Current stack:
- Python, aiogram 3.x
- PostgreSQL, SQLAlchemy, asyncpg
- Alembic migrations
- ReportLab PDF invoices
- pydantic-settings and environment variables

Extend the existing codebase rather than replacing the stack without a technical reason. Enforce admin authorization and customer ownership, validate input, preserve order/invoice snapshots, record status history, keep secrets out of source control, and handle failures safely.

## 13. Roadmap

1. Foundation, branding, navigation, service catalogue.
2. Customer profiles and saved projects.
3. Order flow, invoice engine, manual payment workflow.
4. Admin Content Studio.
5. Admin operations, roles, reports, audit trail.
6. End-to-end testing and production readiness.

## 14. Pending decisions

1. Order modifications: admin-only; customer edits before payment confirmation; or customer requests changes for admin approval.
2. Cancellation: customer requests admin review; customer cancels directly before payment confirmation; or admin-only.
3. Notifications: all order updates and announcements; order/invoice only; or custom categories.
4. Saved projects: multiple or one.
5. Admin roles: Owner/Manager/Support Agent or Owner/Admin only.
6. Whether a Takes Premium package exists, and its approved price/inclusions.
7. Official Telegram support username.
8. Production SOL payment wallet.

## 15. Acceptance criteria

Production readiness requires tested customer and admin flows; correct catalogue and invoice snapshots; customer data isolation; manual-only payment confirmation; working admin order/status controls; editable customer-facing content; secure secrets/configuration; tested migrations and failure handling.

**Product principle:** A premium promotional-media brand presented through a secure, reliable Telegram order, invoice, and administration system.
