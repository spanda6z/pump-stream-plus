"""Admin Support section."""

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.customer import support_kb, back_to_main_kb
from bot.services.settings_service import SettingsService

router = Router(name="support")


@router.callback_query(F.data == "menu:support")
async def support_menu(callback: CallbackQuery, session: AsyncSession) -> None:
    settings = SettingsService(session)
    username = await settings.get_support_username()
    text = (
        "<b>PUMP STREAM SUPPORT</b>\n\n"
        "Need assistance with an order, invoice, payment, or promotional package?\n\n"
        "Our support team is available to assist you."
    )
    await callback.message.edit_text(
        text,
        reply_markup=support_kb(username),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("support:"))
async def support_topic(callback: CallbackQuery, session: AsyncSession) -> None:
    topic = callback.data.split(":")[1]
    messages = {
        "order": (
            "For order assistance, please contact the admin with your order reference "
            "(visible under My Orders). Include any relevant details so we can help quickly."
        ),
        "payment": (
            "For payment questions, reply with your order reference and transaction signature. "
            "An administrator will review and update the payment status manually."
        ),
        "package": (
            "For package or pricing enquiries, open a chat with the official support account "
            "or describe your question here and our team will respond."
        ),
    }
    settings = SettingsService(session)
    username = await settings.get_support_username()
    body = messages.get(topic, "Please contact support for further assistance.")
    await callback.message.edit_text(
        f"<b>Support</b>\n\n{body}",
        reply_markup=support_kb(username),
        parse_mode="HTML",
    )
    await callback.answer()
