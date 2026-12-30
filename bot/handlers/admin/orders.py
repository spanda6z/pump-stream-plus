"""Admin order & payment status management."""

from aiogram import Router, F, Bot
from html import escape
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import OrderStatus, PaymentStatus
from bot.keyboards.admin import (
    admin_orders_kb,
    admin_order_actions_kb,
    payment_status_kb,
    order_status_kb,
    admin_main_kb,
)
from bot.middlewares.auth import AdminOnlyMiddleware
from bot.services.order_service import OrderService
from bot.services.invoice_service import InvoiceService
from bot.states import AdminStates

router = Router(name="admin_orders")
router.message.middleware(AdminOnlyMiddleware())
router.callback_query.middleware(AdminOnlyMiddleware())


@router.callback_query(F.data.startswith("admin:orders"))
async def list_orders(callback: CallbackQuery, session: AsyncSession) -> None:
    parts = callback.data.split(":")
    page = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
    svc = OrderService(session)
    orders = await svc.list_orders(limit=15, offset=page * 15)
    await callback.message.edit_text(
        "<b>Manage Orders</b>\n\nSelect an order:",
        reply_markup=admin_orders_kb(orders, page),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_order:"))
async def view_order(callback: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(callback.data.split(":")[1])
    svc = OrderService(session)
    order = await svc.get_order_by_id(order_id)
    if not order:
        await callback.answer("Order not found.", show_alert=True)
        return

    user = order.user
    text = (
        f"<b>Order {escape(order.reference)}</b>\n\n"
        f"Service: {escape(order.service_name_snapshot or '—')}\n"
        f"Package: {escape(order.package_name_snapshot or '—')} · {order.total_sol:g} SOL\n"
        f"Project: {escape(order.project_name[:100])} (${escape(order.token_ticker)})\n"
        f"URL: {escape(order.pump_fun_url[:80])}\n"
        f"Contact: @{escape(str(order.contact_username or (user.username if user else '—')))}\n"
        f"Telegram ID: {user.telegram_id if user else '—'}\n\n"
        f"Order status: {escape(order.status.value)}\n"
        f"Payment status: {escape(order.payment_status.value)}\n"
        f"Created: {order.created_at.strftime('%Y-%m-%d %H:%M') if order.created_at else '—'}"
    )
    if order.extra_data:
        text += f"\n\nCustomer notes:\n{escape(order.extra_data[:200])}"
    if order.notes:
        text += f"\n\n<b>Internal notes:</b>\n{escape(order.notes[:200])}"

    await callback.message.edit_text(
        text,
        reply_markup=admin_order_actions_kb(order.id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_status:"))
async def choose_order_status(callback: CallbackQuery) -> None:
    order_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "Select new order status:",
        reply_markup=order_status_kb(order_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set_status:"))
async def set_order_status(
    callback: CallbackQuery, session: AsyncSession, bot: Bot
) -> None:
    _, order_id_s, status_val = callback.data.split(":", 2)
    order_id = int(order_id_s)
    try:
        new_status = OrderStatus(status_val)
    except ValueError:
        await callback.answer("Invalid status.", show_alert=True)
        return

    svc = OrderService(session)
    order = await svc.get_order_by_id(order_id)
    if not order:
        await callback.answer("Order not found.", show_alert=True)
        return

    await svc.update_order_status(order, new_status, callback.from_user.id)
    await session.commit()

    if order.user:
        try:
            await bot.send_message(
                order.user.telegram_id,
                f"Update for order <code>{escape(order.reference)}</code>\n"
                f"New status: <b>{new_status.value.replace('_', ' ').title()}</b>",
                parse_mode="HTML",
            )
        except Exception:
            pass

    await callback.answer("Status updated.")
    callback.data = f"admin_order:{order_id}"
    await view_order(callback, session)


@router.callback_query(F.data.startswith("admin_pay:"))
async def choose_payment_status(callback: CallbackQuery) -> None:
    order_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "Select new payment status:",
        reply_markup=payment_status_kb(order_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set_pay:"))
async def set_payment_status(
    callback: CallbackQuery, session: AsyncSession, bot: Bot
) -> None:
    _, order_id_s, status_val = callback.data.split(":", 2)
    order_id = int(order_id_s)
    try:
        new_status = PaymentStatus(status_val)
    except ValueError:
        await callback.answer("Invalid status.", show_alert=True)
        return

    svc = OrderService(session)
    order = await svc.get_order_by_id(order_id)
    if not order:
        await callback.answer("Order not found.", show_alert=True)
        return

    await svc.update_payment_status(order, new_status, callback.from_user.id)
    await session.commit()

    if order.user:
        try:
            await bot.send_message(
                order.user.telegram_id,
                f"Payment update for order <code>{order.reference}</code>\n"
                f"New payment status: <b>{new_status.value.replace('_', ' ').title()}</b>",
                parse_mode="HTML",
            )
        except Exception:
            pass

    await callback.answer("Payment status updated.")
    callback.data = f"admin_order:{order_id}"
    await view_order(callback, session)


@router.callback_query(F.data == "admin:search_order")
async def search_order_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.searching_order)
    await callback.message.edit_text(
        "Send the order reference (e.g. PS-000001):",
    )
    await callback.answer()


@router.message(AdminStates.searching_order)
async def search_order(message: Message, session: AsyncSession, state: FSMContext) -> None:
    ref = (message.text or "").strip().upper()
    svc = OrderService(session)
    order = await svc.get_order_by_reference(ref)
    await state.clear()
    if not order:
        await message.answer("Order not found.", reply_markup=admin_main_kb())
        return
    user = order.user
    text = (
        f"<b>Order {escape(order.reference)}</b>\n\n"
        f"Service: {escape(order.service_name_snapshot or '—')}\n"
        f"Package: {escape(order.package_name_snapshot or '—')} · {order.total_sol:g} SOL\n"
        f"Project: {escape(order.project_name)} (${escape(order.token_ticker)})\n"
        f"Contact: @{escape(str(order.contact_username or (user.username if user else '—')))}\n"
        f"Order status: {order.status.value}\n"
        f"Payment status: {order.payment_status.value}"
    )
    await message.answer(text, reply_markup=admin_order_actions_kb(order.id), parse_mode="HTML")


@router.callback_query(F.data.startswith("admin_invoice:"))
async def admin_view_invoice(callback: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(callback.data.split(":")[1])
    svc = OrderService(session)
    order = await svc.get_order_by_id(order_id)
    if not order or not order.invoice:
        await callback.answer("Invoice not found.", show_alert=True)
        return
    inv_svc = InvoiceService(session)
    text = inv_svc.format_invoice_message(order, order.invoice)
    await callback.message.answer(text, parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("admin_note:"))
async def add_note_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    order_id = int(callback.data.split(":")[1])
    await state.set_state(AdminStates.adding_order_note)
    await state.update_data(note_order_id=order_id)
    await callback.message.edit_text(
        "Send the internal note for this order.\n"
        "Notes are only visible to admins."
    )
    await callback.answer()


@router.message(AdminStates.adding_order_note)
async def save_order_note(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    order_id = data.get("note_order_id")
    note = (message.text or "").strip()
    if not note:
        await message.answer("Note cannot be empty.")
        return
    if len(note) > 2000:
        await message.answer("Note too long (max 2000 characters).")
        return

    svc = OrderService(session)
    order = await svc.get_order_by_id(order_id)
    if not order:
        await message.answer("Order not found.")
        await state.clear()
        return

    from datetime import datetime, timezone
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    admin_tag = message.from_user.username or str(message.from_user.id)
    entry = f"[{stamp} @{admin_tag}] {note}"
    if order.notes:
        order.notes = order.notes.rstrip() + "\n" + entry
    else:
        order.notes = entry
    await session.commit()
    await state.clear()
    await message.answer(
        f"Note added to <code>{order.reference}</code>.",
        reply_markup=admin_order_actions_kb(order.id),
        parse_mode="HTML",
    )
