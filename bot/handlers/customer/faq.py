"""FAQ system."""

from html import escape

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import FAQ
from bot.keyboards.customer import faq_list_kb, back_to_main_kb

router = Router(name="faq")


@router.callback_query(F.data == "menu:faq")
async def faq_list(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(
        select(FAQ).where(FAQ.is_published.is_(True)).order_by(FAQ.sort_order)
    )
    faqs = list(result.scalars().all())
    if not faqs:
        await callback.message.edit_text(
            "❓ <b>FAQ</b>\n\nNo published FAQs at the moment.",
            reply_markup=back_to_main_kb(),
            parse_mode="HTML",
        )
    else:
        await callback.message.edit_text(
            "❓ <b>Frequently Asked Questions</b>\n\nSelect a question:",
            reply_markup=faq_list_kb(faqs),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data.startswith("faq:"))
async def faq_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    faq_id = int(callback.data.split(":")[1])
    result = await session.execute(
        select(FAQ).where(FAQ.id == faq_id, FAQ.is_published.is_(True))
    )
    faq = result.scalar_one_or_none()
    if not faq:
        await callback.answer("FAQ not found.", show_alert=True)
        return

    all_faqs = await session.execute(
        select(FAQ).where(FAQ.is_published.is_(True)).order_by(FAQ.sort_order)
    )
    faqs = list(all_faqs.scalars().all())

    text = f"<b>{escape(faq.question)}</b>\n\n{escape(faq.answer)}"
    await callback.message.edit_text(
        text,
        reply_markup=faq_list_kb(faqs),
        parse_mode="HTML",
    )
    await callback.answer()
