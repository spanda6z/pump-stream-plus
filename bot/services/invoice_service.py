"""Invoice generation (message + optional PDF)."""

from decimal import Decimal
from io import BytesIO
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Invoice, Order, PaymentStatus
from bot.services.settings_service import SettingsService


class InvoiceService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_invoice(self, order: Order) -> Invoice:
        settings = SettingsService(self.session)
        wallet = await settings.get_payment_wallet()
        prefix = await settings.get_invoice_prefix()

        inv_ref = f"INV-{order.reference}"

        invoice = Invoice(
            reference=inv_ref,
            order_id=order.id,
            amount_sol=order.total_sol,
            payment_wallet=wallet or "NOT CONFIGURED — contact support",
            status=PaymentStatus.AWAITING_PAYMENT,
        )
        self.session.add(invoice)
        await self.session.flush()
        return invoice

    def format_invoice_message(self, order: Order, invoice: Invoice) -> str:
        pkg = order.package
        service_name = pkg.service.name if pkg and pkg.service else "—"
        package_name = pkg.name if pkg else "—"
        inclusions = pkg.inclusions or "See package details"
        wallet = invoice.payment_wallet

        lines = [
            "━━━━━━━━━━━━━━━━━━━━",
            "PUMP STREAM — INVOICE",
            "━━━━━━━━━━━━━━━━━━━━",
            "",
            f"Invoice:  {invoice.reference}",
            f"Order:    {order.reference}",
            f"Date:     {invoice.issued_at.strftime('%Y-%m-%d %H:%M UTC') if invoice.issued_at else '—'}",
            "",
            f"Customer: @{order.contact_username or order.user.username or order.user.telegram_id}",
            f"Project:  {order.project_name}",
            f"Ticker:   ${order.token_ticker}",
            "",
            f"Service:  {service_name}",
            f"Package:  {package_name}",
            f"Includes: {inclusions}",
            "",
            f"Amount Due:  {order.total_sol:g} SOL",
            "",
            "PAYMENT INSTRUCTIONS",
            "Send the exact amount to the wallet below.",
            "After payment, reply to this chat or contact support with your transaction signature.",
            "",
            f"Wallet: `{wallet}`",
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

        data = [
            ["Invoice", invoice.reference],
            ["Order", order.reference],
            ["Date", invoice.issued_at.strftime("%Y-%m-%d %H:%M UTC") if invoice.issued_at else "—"],
            ["Customer", f"@{order.contact_username or order.user.username or order.user.telegram_id}"],
            ["Project", order.project_name],
            ["Ticker", f"${order.token_ticker}"],
            ["Service", order.package.service.name if order.package and order.package.service else "—"],
            ["Package", order.package.name if order.package else "—"],
            ["Amount Due", f"{order.total_sol:g} SOL"],
            ["Payment Wallet", invoice.payment_wallet],
            ["Status", invoice.status.value.replace("_", " ").title()],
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
        story.append(
            Paragraph(
                "Payment is confirmed manually by the Pump Stream administration team. "
                "Do not rely on automated on-chain verification.",
                body,
            )
        )
        story.append(Spacer(1, 8))
        story.append(Paragraph("Thank you for choosing Pump Stream.", body))

        doc.build(story)
        buffer.seek(0)
        return buffer.read()
