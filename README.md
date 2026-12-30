# Pump Stream

**PROMOTION. VISIBILITY. EXPOSURE.**

Professional Telegram bot for Pump.fun promotional service order intake, invoicing, and administration.

> This bot is strictly an **order management and invoicing platform**.  
> It does **not** execute campaigns, publish takes/callouts, run livestreams, or automatically verify blockchain payments.  
> All payment confirmation and promotional fulfilment are handled manually by the administration team.

---

## Features

### Customer
- Branded main menu with Our Services, My Account, Announcements and support
- Service & package catalogue (Takes / Callouts / Livestream)
- Guided order form with project details, review & confirm
- Duplicate-submit protection for each order draft
- Invoice message + PDF with manual payment instructions
- My Orders history with status & invoice access
- Direct Admin Support contact
- Published FAQ, announcements and document centre

### Administrator (`/admin`)
- Dashboard overview (counts by status)
- Manage & search orders
- Manual order and payment status updates (independent workflows)
- Service pages and package catalogue editing, pricing and availability controls
- Customer records, searchable by Telegram ID, username or display name
- Invoice browser with separate invoice-record and order-invoice navigation
- Configure and validate payment wallet & support username
- Create, edit, publish and unpublish announcements
- Upload and activate a customer welcome banner
- Broadcast messages to all users
- FAQ and document publishing controls

---

## Stack

| Component        | Technology              |
|------------------|-------------------------|
| Bot framework    | aiogram 3.x             |
| Database         | PostgreSQL + SQLAlchemy |
| Migrations       | Alembic                 |
| PDF invoices     | ReportLab               |
| Config           | pydantic-settings + .env|

---

## Quick Start

### 1. Clone & environment

```bash
git clone https://github.com/spanda6z/pump-stream-plus.git
cd pump-stream-plus
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:

```env
BOT_TOKEN=123456:ABC-DEF...
ADMIN_IDS=your_telegram_user_id
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/pump_stream
SUPPORT_USERNAME=YourSupportHandle
PAYMENT_WALLET=YourSolanaWalletAddress
```

### 2. Database

Create the database, then either:

```bash
# Development: tables created on startup + seed data
python -m bot.main
```

or apply the checked-in schema migration (recommended for existing installations):

```bash
alembic upgrade head
```

The migration creates newly introduced tables, adds the order submission key and
status values, and backfills historical service/package snapshots from linked
catalogue records. New orders retain their service name, package name, inclusions,
duration/quantity, and price even if the catalogue is edited later. Back up the
database before applying migrations.

### 3. Run

**Polling (recommended for VPS / development):**

```bash
python -m bot.main
```

**Webhook (set `WEBHOOK_HOST` and optionally `WEBHOOK_SECRET` in `.env`):**

```bash
python -m bot.main
# bot listens on :8080 — put a reverse proxy in front
```

---

## Operations Guide

See [docs/OPERATIONS_GUIDE.md](docs/OPERATIONS_GUIDE.md) for administrator workflows, manual payment review, content publishing, and maintenance guidance.

## Admin Access

Only Telegram user IDs listed in `ADMIN_IDS` (or stored in the `admins` table) can use `/admin`.

On first run the bot seeds:
- 3 services (Takes, Callouts, Livestream)
- All packages from the master prompt
- 8 standard FAQs

Configure the **payment wallet** and **support username** via Admin Panel → Bot Settings before taking real orders.

---

## Project Structure

```
bot/
  config.py           # settings
  main.py             # entry point
  states.py           # FSM
  db/
    base.py
    models.py
  handlers/
    customer/         # order flow, account, catalogue, announcements, FAQ, docs, support
    admin/            # panel, orders, settings, announcements, broadcast
  keyboards/
  middlewares/        # DB session + admin auth
  services/           # order, invoice, settings, seed
alembic/
docs/
```

---

## Important Scope Notes

- Payment status is **never** changed automatically from chain data.
- Payment and order/fulfilment statuses are independent.
- No promotional fulfilment is performed by the bot.
- Order drafts use unique submission keys to prevent duplicate orders on repeated confirmation callbacks.
- Wallet address is fully configurable; never hard-code production wallets in source.
- Customers can only see their own orders (ownership checked by Telegram user ID).

---

## Deployment Tips

1. Use a process manager (`systemd`, Docker, Railway, etc.).
2. Keep `.env` out of version control.
3. Back up the PostgreSQL database regularly.
4. For high availability prefer webhook + reverse proxy (nginx/Caddy) with TLS.
5. Monitor logs for Telegram API errors and database connectivity.
6. GitHub Actions compiles Python sources and runs the unit test suite on pushes and pull requests.

---

## License

Private / proprietary for Pump Stream operations. All rights reserved.

---

**PUMP STREAM**  
PROMOTION. VISIBILITY. EXPOSURE.
