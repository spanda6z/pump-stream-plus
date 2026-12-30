"""Customer order flow: service → package → details → review → confirm."""

from html import escape
from decimal import Decimal
import re
from typing import Optional
from uuid import uuid4

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.config import get_settings
from bot.db.models import Service, Package
from bot.keyboards.customer import (
    services_kb,
    packages_kb,
    order_review_kb,
    cancel_kb,
    main_menu_kb,
)
from bot.services.order_service import OrderService
from bot.services.invoice_service import InvoiceService
from bot.services.settings_service import SettingsService
from bot.services.validation import is_valid_pump_fun_url
from bot.states import OrderStates

router = Router(name="order")


@router.callback_query(F.data == "menu:order")
async def start_order(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await state.clear()
    await state.update_data(submission_key=uuid4().hex)
    result = await session.execute(
        select(Service).where(Service.is_active.is_(True)).order_by(Service.sort_order)
    )
    services = list(result.scalars().all())
    if not services:
        await callback.answer("No services available at the moment.", show_alert=True)
        return
    await state.set_state(OrderStates.selecting_service)
    await callback.message.edit_text(
        "<b>Select a promotional service</b>\n\nChoose one of the options below.",
        reply_markup=services_kb(services),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(OrderStates.selecting_service, F.data.startswith("service:"))
async def select_service(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    service_id = int(callback.data.split(":")[1])
    result = await session.execute(
        select(Service).where(Service.id == service_id, Service.is_active.is_(True))
    )
    service = result.scalar_one_or_none()
    if not service:
        await callback.answer("Service not found.", show_alert=True)
        return

    pkgs = await session.execute(
        select(Package)
        .where(Package.service_id == service.id, Package.is_active.is_(True))
        .order_by(Package.sort_order)
    )
    packages = list(pkgs.scalars().all())
    if not packages:
        await callback.answer("No packages available for this service.", show_alert=True)
        return

    await state.update_data(service_id=service.id, service_name=service.name)
    await state.set_state(OrderStates.selecting_package)
    await callback.message.edit_text(
        f"<b>{escape(service.name)}</b>\n\nSelect a package:",
        reply_markup=packages_kb(packages, service.id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(OrderStates.selecting_package, F.data.startswith("package:"))
async def select_package(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    package_id = int(callback.data.split(":")[1])
    result = await session.execute(
        select(Package)
        .where(Package.id == package_id, Package.is_active.is_(True))
        .options(selectinload(Package.service))
    )
    package = result.scalar_one_or_none()
    if not package:
        await callback.answer("Package not found.", show_alert=True)
        return

    await state.update_data(
        package_id=package.id,
        package_name=package.name,
        price_sol=str(package.price_sol),
        inclusions=package.inclusions or "",
        duration_or_qty=package.duration_or_qty or "",
        service_code=package.service.code if package.service else "",
    )
    await state.set_state(OrderStates.entering_project_name)
    await callback.message.edit_text(
        "<b>Project / Token Name</b>\n\nPlease enter the full name of your project or token.",
        reply_markup=cancel_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(OrderStates.entering_project_name)
async def enter_project_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if len(name) < 2 or len(name) > 150 or len(escape(name)) > 500:
        await message.answer("Please enter a valid project name (2–150 characters).")
        return
    await state.update_data(project_name=name)
    await state.set_state(OrderStates.entering_ticker)
    await message.answer(
        "<b>Token Ticker</b>\n\nEnter the token ticker (e.g. PUMP).",
        reply_markup=cancel_kb(),
        parse_mode="HTML",
    )


@router.message(OrderStates.entering_ticker)
async def enter_ticker(message: Message, state: FSMContext) -> None:
    ticker = (message.text or "").strip().lstrip("$").upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{0,19}", ticker):
        await message.answer("Please enter a valid ticker using letters, numbers, dots, underscores or hyphens.")
        return
    await state.update_data(token_ticker=ticker)
    await state.set_state(OrderStates.entering_pump_url)
    await message.answer(
        "<b>Pump.fun Token URL</b>\n\nPaste the full Pump.fun URL for your token.",
        reply_markup=cancel_kb(),
        parse_mode="HTML",
    )


@router.message(OrderStates.entering_pump_url)
async def enter_pump_url(message: Message, state: FSMContext) -> None:
    url = (message.text or "").strip()
    if not is_valid_pump_fun_url(url):
        await message.answer(
            "Please provide a valid HTTPS Pump.fun URL (pump.fun or a Pump.fun subdomain)."
        )
        return
    await state.update_data(pump_fun_url=url)
    await state.set_state(OrderStates.entering_contact)
    await message.answer(
        "<b>Contact</b>\n\nEnter your Telegram username (without @) or preferred contact.",
        reply_markup=cancel_kb(),
        parse_mode="HTML",
    )


@router.message(OrderStates.entering_contact)
async def enter_contact(message: Message, state: FSMContext) -> None:
    contact = (message.text or "").strip().lstrip("@")
    if len(contact) < 2 or len(contact) > 64 or len(escape(contact)) > 250:
        await message.answer("Please enter a valid username or contact (2–64 characters).")
        return
    await state.update_data(contact_username=contact)

    data = await state.get_data()
    service_code = data.get("service_code", "")

    if service_code == "takes":
        prompt = (
            "<b>Additional Information (Takes)</b>\n\n"
            "Provide:\n"
            "• Video / media link (if any)\n"
            "• Preferred promotional content / messaging\n"
            "• Any additional instructions\n\n"
            "You can write everything in one message."
        )
    elif service_code == "callouts":
        prompt = (
            "<b>Additional Information (Callouts)</b>\n\n"
            "Provide preferred promotional message and any extra instructions."
        )
    else:
        prompt = (
            "<b>Additional Information (Livestream)</b>\n\n"
            "Provide livestream preferences, project highlights, and any extra instructions."
        )

    await state.set_state(OrderStates.entering_extra)
    await message.answer(prompt, reply_markup=cancel_kb(), parse_mode="HTML")


@router.message(OrderStates.entering_extra)
async def enter_extra(message: Message, state: FSMContext) -> None:
    extra = (message.text or "").strip()
    if len(extra) > 2000 or len(escape(extra)) > 1200:
        await message.answer("Please keep additional instructions under 2,000 characters and within the message display limit.")
        return
    await state.update_data(extra_data=extra or None)
    await show_review(message, state)


async def show_review(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    text = (
        "<b>PUMP STREAM — ORDER SUMMARY</b>\n\n"
        f"<b>Service:</b> {escape(str(data.get('service_name') or '—')[:60])}\n"
        f"<b>Package:</b> {escape(str(data.get('package_name') or '—')[:60])}\n"
        f"<b>Details:</b> {escape(str(data.get('duration_or_qty') or '—')[:60])}\n"
        f"<b>Inclusions:</b> {escape(str(data.get('inclusions') or '—')[:100])}\n\n"
        f"<b>Project:</b> {escape(str(data.get('project_name') or '—')[:100])}\n"
        f"<b>Ticker:</b> ${escape(str(data.get('token_ticker') or '—'))}\n"
        f"<b>Pump.fun:</b> {escape(str(data.get('pump_fun_url') or '—'))}\n"
        f"<b>Contact:</b> @{escape(str(data.get('contact_username') or '—')[:50])}\n"
    )
    if data.get("extra_data"):
        text += f"\n<b>Additional notes:</b>\n{escape(str(data.get('extra_data'))[:160])}\n"
    text += f"\n<b>Total:</b> {escape(str(data.get('price_sol') or '—'))} SOL\n\n"
    text += "Please review carefully before confirming."

    await state.set_state(OrderStates.reviewing_order)
    await message.answer(text, reply_markup=order_review_kb(), parse_mode="HTML")

@router.callback_query(OrderStates.reviewing_order, F.data == "order:edit")
async def edit_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(OrderStates.entering_project_name)
    await callback.message.edit_text(
        "<b>Project / Token Name</b>\n\nPlease enter the full name of your project or token.",
        reply_markup=cancel_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "order:cancel")
async def cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "Order cancelled.\n\nYou can start again anytime from the main menu.",
        reply_markup=main_menu_kb(),
    )
    await callback.answer()


@router.callback_query(OrderStates.reviewing_order, F.data == "order:confirm")
async def confirm_order(
    callback: CallbackQuery,
    session: AsyncSession,
    state: FSMContext,
    bot: Bot,
) -> None:
    data = await state.get_data()
    required = ["package_id", "project_name", "token_ticker", "pump_fun_url", "submission_key", "price_sol"]
    if not all(k in data for k in required):
        await callback.answer("Order data incomplete. Please start again.", show_alert=True)
        await state.clear()
        return

    order_svc = OrderService(session)
    inv_svc = InvoiceService(session)
    settings = get_settings()

    user = await order_svc.get_or_create_user(
        telegram_id=callback.from_user.id,
        username=callback.from_user.username,
        first_name=callback.from_user.first_name,
        last_name=callback.from_user.last_name,
    )

    result = await session.execute(
        select(Package)
        .where(Package.id == data["package_id"])
        .options(selectinload(Package.service))
    )
    package = result.scalar_one_or_none()
    if not package or not package.is_active or package.service is None or not package.service.is_active:
        await callback.answer("This package or service is no longer available. Please select another option.", show_alert=True)
        await state.clear()
        return

    try:
        order, created = await order_svc.create_order(
            user=user,
            package=package,
            project_name=data["project_name"],
            token_ticker=data["token_ticker"],
            pump_fun_url=data["pump_fun_url"],
            contact_username=data.get("contact_username"),
            extra_data=data.get("extra_data"),
            submission_key=data["submission_key"],
            expected_price=Decimal(data["price_sol"]),
        )
    except ValueError as exc:
        await session.rollback()
        await state.clear()
        await callback.answer(str(exc), show_alert=True)
        return
    invoice = await inv_svc.create_invoice(order)
    await session.commit()

    order = await order_svc.get_order_by_id(order.id)

    inv_text = inv_svc.format_invoice_message(order, invoice)
    await callback.message.edit_text(
        f"<b>Order received</b>\n\n"
        f"Reference: <code>{order.reference}</code>\n\n"
        f"Your invoice is below. Payment confirmation is handled manually by the Pump Stream team.",
        parse_mode="HTML",
    )
    await callback.message.answer(inv_text, parse_mode="HTML")

    try:
        pdf_bytes = inv_svc.generate_pdf(order, invoice)
        from aiogram.types import BufferedInputFile
        await callback.message.answer_document(
            BufferedInputFile(pdf_bytes, filename=f"{invoice.reference}.pdf"),
            caption=f"Invoice {invoice.reference}",
        )
    except Exception:
        pass

    await callback.message.answer(
        "Thank you. You can track this order under <b>My Orders</b>.",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )
    await state.clear()
    await callback.answer()

    if not created:
        return

    customer_contact = order.contact_username or callback.from_user.username or "—"
    admin_text = (
        f"<b>New Order</b>\n"
        f"Ref: <code>{escape(order.reference)}</code>\n"
        f"Service: {escape(order.service_name_snapshot or '—')}\n"
        f"Package: {escape(order.package_name_snapshot or '—')} · {order.total_sol:g} SOL\n"
        f"Project: {escape(order.project_name)} (${escape(order.token_ticker)})\n"
        f"Customer: @{escape(str(customer_contact))} ({callback.from_user.id})"
    )
    for admin_id in settings.admin_id_list:
        try:
            await bot.send_message(admin_id, admin_text, parse_mode="HTML")
        except Exception:
            pass
