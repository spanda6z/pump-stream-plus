"""Invoice generation (message + optional PDF)."""

from decimal import Decimal
from html import escape
from io import BytesIO
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Invoice, Order, PaymentStatus
from bot.services.settings_service import SettingsService


class InvoiceService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_invoice(self, order: Order) -> Invoice:
        existing = await self.session.scalar(
            select(Invoice).where(Invoice.order_id == order.id)
        )
        if existing:
            return existing

        settings = SettingsService(self.session)
        wallet = await settings.get_payment_wallet()
        inv_ref = f"INV-{order.reference}"

        invoice = Invoice(
            reference=inv_ref,
            order_id=order.id,
            amount_sol=order.total_sol,
            payment_wallet=wallet or "NOT CONFIGURED — contact support",
            status=PaymentStatus.AWAITING_PAYMENT,
        )
        # A savepoint keeps the caller's transaction usable if another request
        # creates the invoice for this order at the same time.
        try:
            async with self.session.begin_nested():
                self.session.add(invoice)
                await self.session.flush()
            return invoice
        except IntegrityError:
            existing = await self.session.scalar(
                select(Invoice).where(Invoice.order_id == order.id)
            )
            if existing is not None:
                return existing
            raise

    def format_invoice_message(self, order: Order, invoice: Invoice) -> str:
        service_name = order.service_name_snapshot or "—"
        package_name = order.package_name_snapshot or "—"
        inclusions = order.package_inclusions_snapshot or "See package details"
        wallet = invoice.payment_wallet

        payment_lines = (
            [
                "Payment wallet is not configured. Do not send funds yet.",
                "Contact Admin Support with your order reference.",
            ]
            if not wallet or wallet.startswith("NOT CONFIGURED")
            else [
                "Send the exact amount to the wallet below.",
                "After payment, contact Admin Support with your order reference if you need assistance.",
                "",
                f"Wallet: <code>{escape(wallet)}</code>",
            ]
        )

        lines = [
            "━━━━━━━━━━━━━━━━━━━━",
            "PUMP STREAM — INVOICE",
            "━━━━━━━━━━━━━━━━━━━━",
            "",
            f"Invoice:  {invoice.reference}",
            f"Order:    {order.reference}",
            f"Date:     {invoice.issued_at.strftime('%Y-%m-%d %H:%M UTC') if invoice.issued_at else '—'}",
            "",
            f"Customer: @{escape(str(order.contact_username or order.user.username or order.user.telegram_id))}",
            f"Project:  {escape(order.project_name[:100])}",
            f"Ticker:   ${escape(order.token_ticker)}",
            "",
            f"Service:  {escape(service_name[:80])}",
            f"Package:  {escape(package_name[:80])}",
            f"Includes: {escape(inclusions[:250])}",
            "",
            f"Amount Due:  {order.total_sol:g} SOL",
            "",
            "PAYMENT INSTRUCTIONS",
            *payment_lines,
            "",
            f"Status: {invoice.status.value.replace('_', ' ').title()}",
            "",
            "Payment confirmation is performed manually by the Pump Stream team.",
            "━━━━━━━━━━━━━━━━━━━━",
        ]
        return "\n".join(lines)

    def generate_pdf(self, order: Order, invoice: Invoice) -> bytes:
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=20 * mm,
            leftMargin=20 * mm,
            topMargin=20 * mm,
            bottomMargin=20 * mm,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "TitleCustom",
            parent=styles["Heading1"],
            fontSize=18,
            textColor=colors.HexColor("#0B1424"),
            spaceAfter=6,
        )
        subtitle = ParagraphStyle(
            "Sub",
            parent=styles["Normal"],
            fontSize=10,
            textColor=colors.HexColor("#1769D2"),
            spaceAfter=12,
        )
        body = ParagraphStyle(
            "Body",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
        )

        story = []
        story.append(Paragraph("PUMP STREAM", title_style))
        story.append(Paragraph("PROMOTION. VISIBILITY. EXPOSURE.", subtitle))
        story.append(Spacer(1, 8))

        def pdf_value(value: object) -> Paragraph:
            return Paragraph(escape(str(value)), body)

        data = [
            ["Invoice", pdf_value(invoice.reference)],
            ["Order", pdf_value(order.reference)],
            ["Date", pdf_value(invoice.issued_at.strftime("%Y-%m-%d %H:%M UTC") if invoice.issued_at else "—")],
            ["Customer", pdf_value(f"@{order.contact_username or order.user.username or order.user.telegram_id}")],
            ["Project", pdf_value(order.project_name)],
            ["Ticker", pdf_value(f"\${order.token_ticker}")],
            ["Service", pdf_value(order.service_name_snapshot or "—")],
            ["Package", pdf_value(order.package_name_snapshot or "—")],
            ["Package Details", pdf_value(order.package_inclusions_snapshot or "See package details")],
            ["Amount Due", pdf_value(f"{order.total_sol:g} SOL")],
            ["Payment Wallet", pdf_value(invoice.payment_wallet)],
            ["Status", pdf_value(invoice.status.value.replace("_", " ").title())],
        ]

        table = Table(data, colWidths=[45 * mm, 120 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#0B1424")),
                    ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ALIGN", (0, 0), (0, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFC9D6")),
                    ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#F7F9FC")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 16))
        payment_note = (
            "The payment wallet is not configured. Do not send funds. Contact Admin Support before paying."
            if not invoice.payment_wallet or invoice.payment_wallet.startswith("NOT CONFIGURED")
            else "Payment is confirmed manually by the Pump Stream administration team. "
            "Do not rely on automated on-chain verification."
        )
        story.append(Paragraph(payment_note, body))
        story.append(Spacer(1, 8))
        story.append(Paragraph("Thank you for choosing Pump Stream.", body))

        doc.build(story)
        buffer.seek(0)
        return buffer.read()
