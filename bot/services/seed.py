"""Seed initial services, packages, and FAQs."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Service, Package, FAQ


async def seed_initial_data(session: AsyncSession) -> None:
    services_data = [
        {
            "code": "takes",
            "name": "Takes Video Promotion",
            "description": "Animated promotional video + scheduled posts",
            "sort_order": 1,
        },
        {
            "code": "callouts",
            "name": "Pump.fun Callouts",
            "description": "Targeted callout promotions on Pump.fun",
            "sort_order": 2,
        },
        {
            "code": "livestream",
            "name": "Pump.fun Livestream",
            "description": "Livestream visibility packages",
            "sort_order": 3,
        },
    ]

    for s in services_data:
        exists = await session.scalar(select(Service).where(Service.code == s["code"]))
        if not exists:
            session.add(Service(**s, is_active=True))
    await session.flush()

    packages = [
        {
            "service_code": "takes",
            "code": "standard",
            "name": "Standard",
            "price_sol": Decimal("3"),
            "inclusions": "30-second animated promotional video · 5 promotional posts · One post every 2 hours (5 posts total)",
            "duration_or_qty": "30s video / 5 posts",
            "sort_order": 1,
        },
        {
            "service_code": "callouts",
            "code": "20",
            "name": "20 Callouts",
            "price_sol": Decimal("1.5"),
            "inclusions": "20 Pump.fun callouts",
            "duration_or_qty": "20 callouts",
            "sort_order": 1,
        },
        {
            "service_code": "callouts",
            "code": "50",
            "name": "50 Callouts",
            "price_sol": Decimal("3"),
            "inclusions": "50 Pump.fun callouts",
            "duration_or_qty": "50 callouts",
            "sort_order": 2,
        },
        {
            "service_code": "callouts",
            "code": "100",
            "name": "100 Callouts",
            "price_sol": Decimal("5.5"),
            "inclusions": "100 Pump.fun callouts",
            "duration_or_qty": "100 callouts",
            "sort_order": 3,
        },
        {
            "service_code": "callouts",
            "code": "150",
            "name": "150 Callouts",
            "price_sol": Decimal("10"),
            "inclusions": "150 Pump.fun callouts",
            "duration_or_qty": "150 callouts",
            "sort_order": 4,
        },
        {
            "service_code": "callouts",
            "code": "200",
            "name": "200 Callouts",
            "price_sol": Decimal("15"),
            "inclusions": "200 Pump.fun callouts",
            "duration_or_qty": "200 callouts",
            "sort_order": 5,
        },
        {
            "service_code": "livestream",
            "code": "3h",
            "name": "3 Hours",
            "price_sol": Decimal("2.5"),
            "inclusions": "3 hours of Pump.fun livestream promotion",
            "duration_or_qty": "3 hours",
            "sort_order": 1,
        },
        {
            "service_code": "livestream",
            "code": "6h",
            "name": "6 Hours",
            "price_sol": Decimal("5"),
            "inclusions": "6 hours of Pump.fun livestream promotion",
            "duration_or_qty": "6 hours",
            "sort_order": 2,
        },
        {
            "service_code": "livestream",
            "code": "12h",
            "name": "12 Hours",
            "price_sol": Decimal("8"),
            "inclusions": "12 hours of Pump.fun livestream promotion",
            "duration_or_qty": "12 hours",
            "sort_order": 3,
        },
        {
            "service_code": "livestream",
            "code": "24h",
            "name": "24 Hours",
            "price_sol": Decimal("12"),
            "inclusions": "24 hours of Pump.fun livestream promotion",
            "duration_or_qty": "24 hours",
            "sort_order": 4,
        },
    ]

    for p in packages:
        service = await session.scalar(select(Service).where(Service.code == p["service_code"]))
        if not service:
            continue
        exists = await session.scalar(
            select(Package).where(Package.service_id == service.id, Package.code == p["code"])
        )
        if exists and p["service_code"] == "takes" and p["code"] == "standard":
            # Keep the confirmed five-post schedule accurate on existing installations.
            exists.inclusions = p["inclusions"]
            exists.duration_or_qty = p["duration_or_qty"]
            exists.is_active = True
        if not exists:
            session.add(
                Package(
                    service_id=service.id,
                    code=p["code"],
                    name=p["name"],
                    price_sol=p["price_sol"],
                    inclusions=p["inclusions"],
                    duration_or_qty=p["duration_or_qty"],
                    is_active=True,
                    sort_order=p["sort_order"],
                )
            )

    # A previously seeded, unapproved Takes Premium package must not remain purchasable.
    takes_service = await session.scalar(select(Service).where(Service.code == "takes"))
    if takes_service:
        unapproved_premium = await session.scalar(
            select(Package).where(
                Package.service_id == takes_service.id,
                Package.code == "premium",
            )
        )
        if unapproved_premium:
            unapproved_premium.is_active = False

    faqs = [
        {
            "question": "What is Pump Stream?",
            "answer": (
                "Pump Stream is a professional order intake and invoicing platform for promotional "
                "services within the Pump.fun ecosystem. We help projects gain visibility through "
                "Takes videos, callouts, and livestream packages. All promotional fulfilment is "
                "handled manually by our team after payment confirmation."
            ),
            "sort_order": 1,
        },
        {
            "question": "What services do you offer?",
            "answer": (
                "We currently offer three main services:\n"
                "• Takes Video Promotion — animated promotional videos with scheduled posts\n"
                "• Pump.fun Callouts — targeted callout packages (20–200)\n"
                "• Pump.fun Livestream — timed livestream visibility (3–24 hours)\n\n"
                "Package details and pricing are shown when you place an order."
            ),
            "sort_order": 2,
        },
        {
            "question": "How do I place an order?",
            "answer": (
                "Tap “Place an Order” from the main menu, select a service and package, then provide "
                "your project details (name, ticker, Pump.fun URL, and any additional instructions). "
                "Review the summary and confirm. You will receive an invoice immediately."
            ),
            "sort_order": 3,
        },
        {
            "question": "How do I pay for a package?",
            "answer": (
                "After confirming your order you will receive an invoice containing the exact amount "
                "in SOL and the official payment wallet address. Send the exact amount from a wallet "
                "you control. Contact Admin Support with your order reference if you need help."
            ),
            "sort_order": 4,
        },
        {
            "question": "How is my payment confirmed?",
            "answer": (
                "Payment confirmation is performed manually by the Pump Stream administration team. "
                "There is no automatic on-chain verification. After sending payment, contact Admin "
                "Support with your order reference if you need assistance. An administrator will "
                "review the payment manually and update its status."
            ),
            "sort_order": 5,
        },
        {
            "question": "How can I check my order status?",
            "answer": (
                "Open “My Orders” from the main menu. You can view every order you have placed, "
                "its current payment status, and the associated invoice."
            ),
            "sort_order": 6,
        },
        {
            "question": "Can I change my order after submission?",
            "answer": (
                "Once an order is submitted it is recorded and an invoice is generated. For changes "
                "please contact Admin Support as soon as possible. We will do our best to accommodate "
                "reasonable requests before promotional work begins."
            ),
            "sort_order": 7,
        },
        {
            "question": "How do I contact support?",
            "answer": (
                "Use the “Admin Support” section in the main menu. You can open a direct chat with "
                "the official support account or select the relevant assistance category. Our team "
                "is available to help with orders, invoices, payments, and package questions."
            ),
            "sort_order": 8,
        },
    ]

    for f in faqs:
        exists = await session.scalar(select(FAQ).where(FAQ.question == f["question"]))
        if not exists:
            session.add(FAQ(question=f["question"], answer=f["answer"], is_published=True, sort_order=f["sort_order"]))
        elif f["question"] == "How is my payment confirmed?":
            # Correct outdated payment instructions on existing installations too.
            exists.answer = f["answer"]

    await session.commit()
