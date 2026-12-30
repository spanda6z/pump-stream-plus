"""Broadcast messages to all known users."""

from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import User, Broadcast
from bot.keyboards.admin import confirm_broadcast_kb, admin_main_kb
from bot.middlewares.auth import AdminOnlyMiddleware
from bot.states import AdminStates

router = Router(name="admin_broadcast")
router.message.middleware(AdminOnlyMiddleware())
router.callback_query.middleware(AdminOnlyMiddleware())


@router.callback_query(F.data == "admin:broadcast")
async def broadcast_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.composing_broadcast)
    await callback.message.edit_text(
        "<b>Broadcast</b>\n\nSend the message you want to broadcast to all users.\n"
        "You will be asked to confirm before sending.",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminStates.composing_broadcast)
async def broadcast_preview(message: Message, state: FSMContext) -> None:
    text = message.text or message.caption or ""
    if not text.strip():
        await message.answer("Empty message. Send text content.")
        return
    await state.update_data(broadcast_text=text)
    await state.set_state(AdminStates.confirming_broadcast)
    await message.answer(
        f"<b>Preview</b>\n\n{text}\n\nSend this to all users?",
        reply_markup=confirm_broadcast_kb(),
        parse_mode="HTML",
    )


@router.callback_query(AdminStates.confirming_broadcast, F.data == "admin:broadcast_confirm")
async def broadcast_send(
    callback: CallbackQuery, session: AsyncSession, state: FSMContext, bot: Bot
) -> None:
    data = await state.get_data()
    text = data.get("broadcast_text", "")
    await state.clear()

    result = await session.execute(select(User.telegram_id).where(User.is_blocked.is_(False)))
    ids = [row[0] for row in result.all()]
    success = 0
    for tid in ids:
        try:
            await bot.send_message(tid, text, parse_mode="HTML")
            success += 1
        except Exception:
            continue

    session.add(
        Broadcast(
            admin_telegram_id=callback.from_user.id,
            message_text=text,
            recipients_count=len(ids),
            success_count=success,
        )
    )
    await session.commit()

    await callback.message.edit_text(
        f"Broadcast complete.\nAttempted: {len(ids)}\nDelivered: {success}",
        reply_markup=admin_main_kb(),
    )
    await callback.answer()
