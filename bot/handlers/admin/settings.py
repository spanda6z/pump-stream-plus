"""Bot settings, packages overview, FAQ/docs stubs."""

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Package, FAQ, Document
from bot.keyboards.admin import admin_main_kb, packages_admin_kb
from bot.middlewares.auth import AdminOnlyMiddleware
from bot.services.settings_service import SettingsService
from bot.states import AdminStates

router = Router(name="admin_settings")
router.message.middleware(AdminOnlyMiddleware())
router.callback_query.middleware(AdminOnlyMiddleware())


@router.callback_query(F.data == "admin:settings")
async def settings_menu(callback: CallbackQuery, session: AsyncSession) -> None:
    svc = SettingsService(session)
    wallet = await svc.get_payment_wallet()
    support = await svc.get_support_username()
    text = (
        "<b>Bot Settings</b>\n\n"
        f"Support username: @{support}\n"
        f"Payment wallet:\n<code>{wallet or 'NOT SET'}</code>\n\n"
        "Use the commands below or buttons to update."
    )
    from aiogram.types import InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Set Payment Wallet", callback_data="admin:set_wallet"))
    builder.row(InlineKeyboardButton(text="Set Support Username", callback_data="admin:set_support"))
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "admin:set_wallet")
async def set_wallet_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.setting_wallet)
    await callback.message.edit_text("Send the Solana payment wallet address:")
    await callback.answer()


@router.message(AdminStates.setting_wallet)
async def set_wallet(message: Message, session: AsyncSession, state: FSMContext) -> None:
    wallet = (message.text or "").strip()
    if len(wallet) < 32 or len(wallet) > 64:
        await message.answer("Invalid wallet address length. Try again or /admin to cancel.")
        return
    svc = SettingsService(session)
    await svc.set("payment_wallet", wallet)
    await session.commit()
    await state.clear()
    await message.answer(f"Payment wallet updated.\n<code>{wallet}</code>", parse_mode="HTML")


@router.callback_query(F.data == "admin:set_support")
async def set_support_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.setting_support)
    await callback.message.edit_text("Send the support Telegram username (without @):")
    await callback.answer()


@router.message(AdminStates.setting_support)
async def set_support(message: Message, session: AsyncSession, state: FSMContext) -> None:
    username = (message.text or "").strip().lstrip("@")
    if len(username) < 3:
        await message.answer("Username too short.")
        return
    svc = SettingsService(session)
    await svc.set("support_username", username)
    await session.commit()
    await state.clear()
    await message.answer(f"Support username set to @{username}")


@router.callback_query(F.data == "admin:packages")
async def manage_packages(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(
        select(Package).order_by(Package.service_id, Package.sort_order)
    )
    packages = list(result.scalars().all())
    await callback.message.edit_text(
        "<b>Manage Packages</b>\n\nSelect a package to edit name, price, inclusions, or active status.",
        reply_markup=packages_admin_kb(packages),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_pkg:"))
async def view_package(callback: CallbackQuery, session: AsyncSession) -> None:
    from bot.keyboards.admin import package_edit_kb
    pkg_id = int(callback.data.split(":")[1])
    result = await session.execute(select(Package).where(Package.id == pkg_id))
    pkg = result.scalar_one_or_none()
    if not pkg:
        await callback.answer("Not found.", show_alert=True)
        return
    active = "Active" if pkg.is_active else "Inactive"
    text = (
        f"<b>Package: {pkg.name}</b>\n\n"
        f"Code: <code>{pkg.code}</code>\n"
        f"Price: <b>{pkg.price_sol:g} SOL</b>\n"
        f"Duration/Qty: {pkg.duration_or_qty or '—'}\n"
        f"Status: {active}\n\n"
        f"<b>Inclusions:</b>\n{pkg.inclusions or '—'}"
    )
    await callback.message.edit_text(text, reply_markup=package_edit_kb(pkg.id), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("pkg_toggle:"))
async def toggle_package(callback: CallbackQuery, session: AsyncSession) -> None:
    pkg_id = int(callback.data.split(":")[1])
    result = await session.execute(select(Package).where(Package.id == pkg_id))
    pkg = result.scalar_one_or_none()
    if not pkg:
        await callback.answer("Not found.", show_alert=True)
        return
    pkg.is_active = not pkg.is_active
    await session.commit()
    await callback.answer(f"{'Enabled' if pkg.is_active else 'Disabled'} {pkg.name}")
    callback.data = f"admin_pkg:{pkg_id}"
    await view_package(callback, session)


@router.callback_query(F.data.startswith("pkg_edit_name:"))
async def edit_pkg_name_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    pkg_id = int(callback.data.split(":")[1])
    await state.set_state(AdminStates.edit_pkg_name)
    await state.update_data(edit_pkg_id=pkg_id)
    await callback.message.edit_text("Send the new package name:")
    await callback.answer()


@router.message(AdminStates.edit_pkg_name)
async def save_pkg_name(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    pkg_id = data.get("edit_pkg_id")
    name = (message.text or "").strip()
    if not name or len(name) > 200:
        await message.answer("Invalid name. Try again.")
        return
    result = await session.execute(select(Package).where(Package.id == pkg_id))
    pkg = result.scalar_one_or_none()
    if not pkg:
        await message.answer("Package not found.")
        await state.clear()
        return
    pkg.name = name
    await session.commit()
    await state.clear()
    await message.answer(f"Package name updated to: <b>{name}</b>", parse_mode="HTML")


@router.callback_query(F.data.startswith("pkg_edit_price:"))
async def edit_pkg_price_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    pkg_id = int(callback.data.split(":")[1])
    await state.set_state(AdminStates.edit_pkg_price)
    await state.update_data(edit_pkg_id=pkg_id)
    await callback.message.edit_text("Send the new price in SOL (e.g. 3.5):")
    await callback.answer()


@router.message(AdminStates.edit_pkg_price)
async def save_pkg_price(message: Message, session: AsyncSession, state: FSMContext) -> None:
    from decimal import Decimal, InvalidOperation
    data = await state.get_data()
    pkg_id = data.get("edit_pkg_id")
    raw = (message.text or "").strip()
    try:
        price = Decimal(raw)
        if price <= 0:
            raise InvalidOperation
    except Exception:
        await message.answer("Invalid price. Send a positive number (e.g. 3 or 5.5).")
        return
    result = await session.execute(select(Package).where(Package.id == pkg_id))
    pkg = result.scalar_one_or_none()
    if not pkg:
        await message.answer("Package not found.")
        await state.clear()
        return
    pkg.price_sol = price
    await session.commit()
    await state.clear()
    await message.answer(f"Price updated to <b>{price:g} SOL</b>", parse_mode="HTML")


@router.callback_query(F.data.startswith("pkg_edit_inc:"))
async def edit_pkg_inc_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    pkg_id = int(callback.data.split(":")[1])
    await state.set_state(AdminStates.edit_pkg_inclusions)
    await state.update_data(edit_pkg_id=pkg_id)
    await callback.message.edit_text("Send the new inclusions text:")
    await callback.answer()


@router.message(AdminStates.edit_pkg_inclusions)
async def save_pkg_inc(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    pkg_id = data.get("edit_pkg_id")
    text = (message.text or "").strip()
    if not text:
        await message.answer("Inclusions cannot be empty.")
        return
    result = await session.execute(select(Package).where(Package.id == pkg_id))
    pkg = result.scalar_one_or_none()
    if not pkg:
        await message.answer("Package not found.")
        await state.clear()
        return
    pkg.inclusions = text
    await session.commit()
    await state.clear()
    await message.answer("Inclusions updated.")


@router.callback_query(F.data.startswith("pkg_edit_dur:"))
async def edit_pkg_dur_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    pkg_id = int(callback.data.split(":")[1])
    await state.set_state(AdminStates.edit_pkg_duration)
    await state.update_data(edit_pkg_id=pkg_id)
    await callback.message.edit_text("Send the new duration/quantity label (e.g. 30s video / 5 posts):")
    await callback.answer()


@router.message(AdminStates.edit_pkg_duration)
async def save_pkg_dur(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    pkg_id = data.get("edit_pkg_id")
    text = (message.text or "").strip()
    result = await session.execute(select(Package).where(Package.id == pkg_id))
    pkg = result.scalar_one_or_none()
    if not pkg:
        await message.answer("Package not found.")
        await state.clear()
        return
    pkg.duration_or_qty = text or None
    await session.commit()
    await state.clear()
    await message.answer("Duration/qty updated.")


@router.callback_query(F.data == "admin:faqs")
async def manage_faqs(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(select(FAQ).order_by(FAQ.sort_order))
    faqs = list(result.scalars().all())
    lines = ["<b>FAQs</b>\n"]
    for f in faqs:
        pub = "✓" if f.is_published else "✗"
        lines.append(f"{pub} {f.question[:50]}")
    lines.append("\nEditing FAQs is currently done via database or seed. Full CRUD UI can be extended.")
    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "admin:documents")
async def manage_documents(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(select(Document).order_by(Document.sort_order))
    docs = list(result.scalars().all())
    lines = ["<b>Documents</b>\n"]
    for d in docs:
        pub = "✓" if d.is_published else "✗"
        lines.append(f"{pub} {d.title}")
    lines.append(
        "\nTo add a document: upload a PDF to the bot in a private chat with an admin, "
        "then store the file_id in the documents table and set is_published=true."
    )
    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "admin:customers")
async def customers_stub(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "<b>Customer Records</b>\n\n"
        "Customer list is available via order detail views. "
        "A dedicated customer browser can be added in a later iteration.",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "admin:invoices")
async def invoices_stub(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "<b>Manage Invoices</b>\n\n"
        "Invoices are linked 1:1 with orders. Open any order and use “View Invoice”.",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "admin:payments")
async def payments_shortcut(callback: CallbackQuery, session: AsyncSession) -> None:
    from bot.handlers.admin.orders import list_orders
    callback.data = "admin:orders"
    await list_orders(callback, session)
