"""Customer order history."""

from html import escape

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.customer import my_orders_kb, order_detail_kb, back_to_main_kb
from bot.services.order_service import OrderService
from bot.services.invoice_service import InvoiceService

router = Router(name="my_orders")


@router.callback_query(F.data == "menu:my_orders")
async def list_my_orders(callback: CallbackQuery, session: AsyncSession) -> None:
    svc = OrderService(session)
    orders = await svc.get_user_orders(callback.from_user.id)
    if not orders:
        await callback.message.edit_text(
            "📋 <b>My Orders</b>\n\nYou have no orders yet.\nTap <b>Place an Order</b> to get started.",
            reply_markup=back_to_main_kb(),
            parse_mode="HTML",
        )
    else:
        await callback.message.edit_text(
            "📋 <b>My Orders</b>\n\nSelect an order to view details:",
            reply_markup=my_orders_kb(orders),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data.startswith("myorder:"))
async def view_my_order(callback: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(callback.data.split(":")[1])
    svc = OrderService(session)
    order = await svc.get_order_by_id(order_id, telegram_id=callback.from_user.id)
    if not order:
        await callback.answer("Order not found.", show_alert=True)
        return

    text = (
        f"<b>Order {escape(order.reference)}</b>\n\n"
        f"<b>Service:</b> {escape((order.service_name_snapshot or '—')[:80])}\n"
        f"<b>Package:</b> {escape((order.package_name_snapshot or '—')[:80])}\n"
        f"<b>Project:</b> {escape(order.project_name[:100])}\n"
        f"<b>Ticker:</b> ${escape(order.token_ticker[:30])}\n"
        f"<b>Total:</b> {order.total_sol:g} SOL\n\n"
        f"<b>Order Status:</b> {escape(order.status.value.replace('_', ' ').title())}\n"
        f"<b>Payment Status:</b> {escape(order.payment_status.value.replace('_', ' ').title())}\n"
        f"<b>Created:</b> {order.created_at.strftime('%Y-%m-%d %H:%M UTC') if order.created_at else '—'}"
    )
    if order.invoice:
        text += f"\n<b>Invoice:</b> {escape(order.invoice.reference)}"

    await callback.message.edit_text(
        text,
        reply_markup=order_detail_kb(order.id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("invoice:"))
async def view_invoice(callback: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(callback.data.split(":")[1])
    svc = OrderService(session)
    order = await svc.get_order_by_id(order_id, telegram_id=callback.from_user.id)
    if not order or not order.invoice:
        await callback.answer("Invoice not found.", show_alert=True)
        return

    inv_svc = InvoiceService(session)
    text = inv_svc.format_invoice_message(order, order.invoice)
    await callback.message.answer(text, parse_mode="HTML")
    await callback.answer()
