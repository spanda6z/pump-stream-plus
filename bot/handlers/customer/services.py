"""Customer service catalogue."""

from html import escape

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Service, Package
from bot.keyboards.customer import back_to_main_kb

router = Router(name="service_catalogue")


@router.callback_query(F.data == "menu:services")
async def service_catalogue(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(
        select(Service).where(Service.is_active.is_(True)).order_by(Service.sort_order)
    )
    services = list(result.scalars().all())
    lines = ["<b>PUMP STREAM — OUR SERVICES</b>", ""]
    for service in services:
        packages_result = await session.execute(
            select(Package)
            .where(Package.service_id == service.id, Package.is_active.is_(True))
            .order_by(Package.sort_order)
        )
        packages = list(packages_result.scalars().all())
        if not packages:
            continue
        lines.extend([f"<b>{escape(service.name[:25])}</b>"])
        if service.description:
            lines.append(escape(service.description[:25]))
        for package in packages:
            details = (package.duration_or_qty or package.inclusions or "")[:25]
            lines.append(
                f"• {escape(package.name[:25])} — <b>{package.price_sol:g} SOL</b>"
                + (f" · {escape(details)}" if details else "")
            )
        lines.append("")
    if len(lines) == 2:
        lines.append("No services are currently available.")
    lines.extend(["Select <b>Place an Order</b> to continue."])
    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=back_to_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer()
