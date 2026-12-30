"""Document centre."""

from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, FSInputFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Document
from bot.keyboards.customer import documents_kb, back_to_main_kb

router = Router(name="documents")


@router.callback_query(F.data == "menu:documents")
async def documents_list(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(
        select(Document)
        .where(Document.is_published.is_(True))
        .order_by(Document.sort_order)
    )
    docs = list(result.scalars().all())
    published = [d for d in docs if d.file_id or d.local_path]
    if not published:
        await callback.message.edit_text(
            "<b>PUMP STREAM — DOCUMENT CENTRE</b>\n\n"
            "No documents are currently available.\n"
            "Please check back later or contact support.",
            reply_markup=back_to_main_kb(),
            parse_mode="HTML",
        )
    else:
        await callback.message.edit_text(
            "<b>PUMP STREAM — DOCUMENT CENTRE</b>\n\n"
            "Available Documents:\nSelect a document to open or download.",
            reply_markup=documents_kb(published),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data.startswith("doc:"))
async def send_document(callback: CallbackQuery, session: AsyncSession, bot: Bot) -> None:
    doc_id = int(callback.data.split(":")[1])
    result = await session.execute(
        select(Document).where(Document.id == doc_id, Document.is_published.is_(True))
    )
    doc = result.scalar_one_or_none()
    if not doc:
        await callback.answer("Document not found.", show_alert=True)
        return

    try:
        if doc.file_id:
            await bot.send_document(callback.from_user.id, doc.file_id, caption=doc.title)
        elif doc.local_path:
            await bot.send_document(
                callback.from_user.id,
                FSInputFile(doc.local_path),
                caption=doc.title,
            )
        else:
            await callback.answer("File not available.", show_alert=True)
            return
        await callback.answer("Document sent.")
    except Exception:
        await callback.answer("Unable to send document. Contact support.", show_alert=True)
