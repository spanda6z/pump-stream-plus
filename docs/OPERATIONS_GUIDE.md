# Pump Stream Operations Guide

This guide covers routine administration of the Telegram bot. It does not describe or automate promotional fulfilment.

## 1. Initial setup

1. Create the Telegram bot with BotFather and place its token in the BOT_TOKEN environment variable.
2. Add the Telegram numeric IDs of trusted administrators to ADMIN_IDS, separated by commas.
3. Configure DATABASE_URL for PostgreSQL.
4. Install dependencies with pip install -r requirements.txt.
5. Back up an existing database before changing its schema.
6. Apply migrations with alembic upgrade head.
7. Start the bot with python -m bot.main.
8. Open /admin from an administrator account and configure the payment wallet and official support username before accepting orders.

Do not commit .env files or production credentials to the repository.

## 2. Payment operations

Payment confirmation is manual. The bot does not monitor Solana, inspect transaction signatures, or confirm transfers automatically.

For each incoming order:

1. Open **Manage Orders** and locate the order reference.
2. Open the associated invoice and compare the amount and destination wallet against the payment evidence supplied through the agreed support process.
3. Review the payment using your own operational checks.
4. Open the order's payment controls and set the appropriate payment status.
5. Keep the order/fulfilment status unchanged until the team is ready to handle the work.
6. Notify the customer if further information is needed.

Payment and fulfilment are independent. Marking payment confirmed does not start promotional fulfilment or mark the order complete. The migration also normalises older payment-derived order statuses while preserving the dedicated payment status.

If the invoice displays **NOT CONFIGURED**, do not ask the customer to send funds. Configure the official wallet in **Bot Settings** and resolve the invoice with the customer before payment.

## 3. Order and catalogue management

- Search orders by reference from **Manage Orders**.
- Use **Customer Records** to inspect a customer's Telegram identity and recent orders. Customer search supports Telegram ID, username, and display name.
- Use **Manage Invoices** to inspect invoice status and download the PDF copy.
- Edit service descriptions and availability under **Manage Services**.
- Edit package names, prices, inclusions, duration/quantity and availability under **Manage Packages**.
- Review the exact package details before re-enabling a package.

Existing orders and invoices retain their original package name, service name, inclusions, duration/quantity, and price snapshots. Editing the catalogue affects new orders only.

## 4. Customer-facing content

- **Manage Announcements:** create, edit, publish and unpublish announcements.
- **Manage Welcome Banners:** upload a Telegram image and activate it for the /start welcome experience.
- **Manage FAQs:** add, edit and publish customer answers.
- **Manage Documents:** upload PDFs, update titles, replace files, and publish or unpublish documents.
- **Broadcast Messages:** use only for official, relevant customer communications.

Check formatting and factual accuracy before publishing customer-facing content. Do not promise delivery times, promotional results, or services that have not been approved by the business.

## 5. Routine security and maintenance

- Keep the bot token, database credentials, production wallet and admin IDs private.
- Limit ADMIN_IDS to trusted operators.
- Use a dedicated PostgreSQL role with only the permissions the bot needs.
- Back up PostgreSQL regularly and test restoration.
- Apply migrations in a controlled maintenance window after taking a backup.
- Monitor application logs and Telegram delivery failures.
- Review administrator access when team membership changes.
- Do not send a payment wallet change to customers until the configured address has been independently verified.

## 6. Scope boundary

Pump Stream is an order intake, invoice and manual administration platform. The team remains responsible for payment review and all promotional fulfilment. The bot does not execute Takes, Callouts, or Livestream work and does not automatically verify on-chain payments.
