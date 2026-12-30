"""Admin panel entry and dashboard."""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.admin import admin_main_kb
from bot.middlewares.auth import AdminOnlyMiddleware
from bot.services.order_service import OrderService

router = Router(name="admin_panel")
router.message.middleware(AdminOnlyMiddleware())
router.callback_query.middleware(AdminOnlyMiddleware())


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "<b>PUMP STREAM — ADMIN PANEL</b>\n\nSelect an option:",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin:main")
async def admin_main(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "<b>PUMP STREAM — ADMIN PANEL</b>\n\nSelect an option:",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "admin:dashboard")
async def dashboard(callback: CallbackQuery, session: AsyncSession) -> None:
    svc = OrderService(session)
    stats = await svc.get_dashboard_stats()
    recent = await svc.list_orders(limit=5)

    lines = [
        "<b>Dashboard Overview</b>\n",
        f"Total orders: <b>{stats['total']}</b>",
        f"Awaiting payment: <b>{stats['awaiting_payment']}</b>",
        f"Payment under review: <b>{stats['under_review']}</b>",
        f"Confirmed payments: <b>{stats['confirmed']}</b>",
        "",
        "<b>Order Handling</b>",
        f"Order recorded: <b>{stats['recorded']}</b>",
        f"Awaiting confirmation: <b>{stats['awaiting_confirmation']}</b>",
        f"Ready for admin handling: <b>{stats['ready_for_admin_handling']}</b>",
        f"In progress: <b>{stats['in_progress']}</b>",
        f"Completed: <b>{stats['completed']}</b>",
        f"Cancelled: <b>{stats['cancelled']}</b>",
        "\n<b>Recent orders</b>",
    ]
    for o in recent:
        lines.append(
            f"• {o.reference} · {o.payment_status.value.replace('_', ' ')} · {o.total_sol:g} SOL"
        )
    if not recent:
        lines.append("No orders yet.")

    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer()
