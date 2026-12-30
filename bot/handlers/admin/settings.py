"""Bot settings, package editor, FAQ & document management."""

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton, BufferedInputFile
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select, func as sqlfunc, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal, InvalidOperation
from html import escape

from bot.db.models import Package, FAQ, Document, Service, User, Order, Invoice
from bot.keyboards.admin import admin_main_kb, packages_admin_kb, package_edit_kb
from bot.middlewares.auth import AdminOnlyMiddleware
from bot.services.settings_service import SettingsService
from bot.services.invoice_service import InvoiceService
from bot.services.validation import is_valid_solana_address, is_valid_telegram_username
from bot.states import AdminStates

router = Router(name="admin_settings")
router.message.middleware(AdminOnlyMiddleware())
router.callback_query.middleware(AdminOnlyMiddleware())


def _escape_like_term(value: str) -> str:
    """Escape user input for a SQL LIKE pattern using backslash as ESCAPE."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.callback_query(F.data == "admin:settings")
async def settings_menu(callback: CallbackQuery, session: AsyncSession) -> None:
    svc = SettingsService(session)
    wallet = await svc.get_payment_wallet()
    support = await svc.get_support_username()
    text = (
        "<b>Bot Settings</b>\n\n"
        f"Support username: @{escape(support)}\n"
        f"Payment wallet:\n<code>{escape(wallet or 'NOT SET')}</code>\n\n"
        "Use the buttons below to update."
    )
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
    if not is_valid_solana_address(wallet):
        await message.answer("Invalid Solana wallet address. Enter a valid base58 public key.")
        return
    svc = SettingsService(session)
    await svc.set("payment_wallet", wallet)
    await session.commit()
    await state.clear()
    await message.answer(f"Payment wallet updated.\n<code>{escape(wallet)}</code>", parse_mode="HTML")


@router.callback_query(F.data == "admin:set_support")
async def set_support_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.setting_support)
    await callback.message.edit_text("Send the support Telegram username (without @):")
    await callback.answer()


@router.message(AdminStates.setting_support)
async def set_support(message: Message, session: AsyncSession, state: FSMContext) -> None:
    username = (message.text or "").strip().lstrip("@")
    if not is_valid_telegram_username(username):
        await message.answer("Enter a valid Telegram username (5–32 letters, numbers, or underscores).")
        return
    svc = SettingsService(session)
    await svc.set("support_username", username)
    await session.commit()
    await state.clear()
    await message.answer(f"Support username set to @{escape(username)}")


# ── Services ──────────────────────────────────────────────────

@router.callback_query(F.data == "admin:services")
async def manage_services(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(select(Service).order_by(Service.sort_order, Service.name))
    services = list(result.scalars().all())
    builder = InlineKeyboardBuilder()
    for service in services:
        status = "✓" if service.is_active else "○"
        builder.row(
            InlineKeyboardButton(
                text=f"{status} {service.name[:40]}",
                callback_data=f"admin_service:{service.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    await callback.message.edit_text(
        "<b>Manage Services</b>\n\nSelect a service to edit its public details or availability.",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_service:"))
async def view_service(callback: CallbackQuery, session: AsyncSession) -> None:
    service_id = int(callback.data.split(":")[1])
    service = await session.get(Service, service_id)
    if service is None:
        await callback.answer("Service not found.", show_alert=True)
        return
    package_count = await session.scalar(
        select(sqlfunc.count(Package.id)).where(Package.service_id == service.id)
    ) or 0
    text = (
        f"<b>{escape(service.name)}</b>\n\n"
        f"Code: <code>{escape(service.code)}</code>\n"
        f"Status: {'Active' if service.is_active else 'Inactive'}\n"
        f"Packages: {package_count}\n\n"
        f"<b>Description</b>\n{escape((service.description or '—')[:500])}"
    )
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Edit Name", callback_data=f"service_edit_name:{service.id}"))
    builder.row(InlineKeyboardButton(text="Edit Description", callback_data=f"service_edit_description:{service.id}"))
    builder.row(
        InlineKeyboardButton(
            text="Disable Service" if service.is_active else "Enable Service",
            callback_data=f"service_toggle:{service.id}",
        )
    )
    builder.row(InlineKeyboardButton(text="« Services", callback_data="admin:services"))
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("service_toggle:"))
async def toggle_service(callback: CallbackQuery, session: AsyncSession) -> None:
    service_id = int(callback.data.split(":")[1])
    service = await session.get(Service, service_id)
    if service is None:
        await callback.answer("Service not found.", show_alert=True)
        return
    service.is_active = not service.is_active
    await session.commit()
    await callback.answer("Service enabled." if service.is_active else "Service disabled.")
    callback.data = f"admin_service:{service_id}"
    await view_service(callback, session)


@router.callback_query(F.data.startswith("service_edit_name:"))
async def edit_service_name_start(callback: CallbackQuery, state: FSMContext) -> None:
    service_id = int(callback.data.split(":")[1])
    await state.update_data(edit_service_id=service_id)
    await state.set_state(AdminStates.edit_service_name)
    await callback.message.edit_text("Send the replacement service name:")
    await callback.answer()


@router.message(AdminStates.edit_service_name)
async def edit_service_name_save(message: Message, session: AsyncSession, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if len(name) < 2 or len(name) > 255 or len(escape(name)) > 800:
        await message.answer("Service name must be 2–255 characters and safe to display.")
        return
    data = await state.get_data()
    service = await session.get(Service, data.get("edit_service_id"))
    if service is None:
        await state.clear()
        await message.answer("Service not found.")
        return
    service.name = name
    await session.commit()
    await state.clear()
    await message.answer(f"Service name updated to <b>{escape(name)}</b>.", parse_mode="HTML")


@router.callback_query(F.data.startswith("service_edit_description:"))
async def edit_service_description_start(callback: CallbackQuery, state: FSMContext) -> None:
    service_id = int(callback.data.split(":")[1])
    await state.update_data(edit_service_id=service_id)
    await state.set_state(AdminStates.edit_service_description)
    await callback.message.edit_text("Send the replacement service description (or - to clear it):")
    await callback.answer()


@router.message(AdminStates.edit_service_description)
async def edit_service_description_save(message: Message, session: AsyncSession, state: FSMContext) -> None:
    description = (message.text or "").strip()
    if description != "-" and len(escape(description)) > 1500:
        await message.answer("Description is too long (maximum 1,500 rendered characters).")
        return
    data = await state.get_data()
    service = await session.get(Service, data.get("edit_service_id"))
    if service is None:
        await state.clear()
        await message.answer("Service not found.")
        return
    service.description = None if description == "-" else description
    await session.commit()
    await state.clear()
    await message.answer("Service description updated.")


# ── Packages ──────────────────────────────────────────────────

@router.callback_query(F.data == "admin:packages")
async def manage_packages(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(
        select(Package).order_by(Package.service_id, Package.sort_order)
    )
    packages = list(result.scalars().all())
    await callback.message.edit_text(
        "<b>Manage Packages</b>\n\nSelect a package to edit, or add a new one.",
        reply_markup=packages_admin_kb(packages),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_pkg:"))
async def view_package(callback: CallbackQuery, session: AsyncSession) -> None:
    pkg_id = int(callback.data.split(":")[1])
    result = await session.execute(select(Package).where(Package.id == pkg_id))
    pkg = result.scalar_one_or_none()
    if not pkg:
        await callback.answer("Not found.", show_alert=True)
        return
    active = "Active" if pkg.is_active else "Inactive"
    text = (
        f"<b>Package: {escape(pkg.name)}</b>\n\n"
        f"Code: <code>{escape(pkg.code)}</code>\n"
        f"Price: <b>{pkg.price_sol:g} SOL</b>\n"
        f"Duration/Qty: {escape(pkg.duration_or_qty or '—')}\n"
        f"Status: {active}\n\n"
        f"<b>Inclusions:</b>\n{escape((pkg.inclusions or '—')[:400])}"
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
    await state.set_state(AdminStates.edit_pkg_name)
    await state.update_data(edit_pkg_id=int(callback.data.split(":")[1]))
    await callback.message.edit_text("Send the new package name:")
    await callback.answer()


@router.message(AdminStates.edit_pkg_name)
async def save_pkg_name(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    name = (message.text or "").strip()
    if not name or len(name) > 200:
        await message.answer("Invalid name. Try again.")
        return
    result = await session.execute(select(Package).where(Package.id == data.get("edit_pkg_id")))
    pkg = result.scalar_one_or_none()
    if not pkg:
        await message.answer("Package not found.")
        await state.clear()
        return
    pkg.name = name
    await session.commit()
    await state.clear()
    await message.answer(f"Package name updated to: <b>{escape(name)}</b>", parse_mode="HTML")


@router.callback_query(F.data.startswith("pkg_edit_price:"))
async def edit_pkg_price_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.edit_pkg_price)
    await state.update_data(edit_pkg_id=int(callback.data.split(":")[1]))
    await callback.message.edit_text("Send the new price in SOL (e.g. 3.5):")
    await callback.answer()


@router.message(AdminStates.edit_pkg_price)
async def save_pkg_price(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    raw = (message.text or "").strip()
    try:
        price = Decimal(raw)
        if not price.is_finite() or price <= 0 or price >= Decimal("1000000000") or max(0, -price.as_tuple().exponent) > 9:
            raise InvalidOperation
    except Exception:
        await message.answer("Invalid price. Send a positive number (e.g. 3 or 5.5).")
        return
    result = await session.execute(select(Package).where(Package.id == data.get("edit_pkg_id")))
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
    await state.set_state(AdminStates.edit_pkg_inclusions)
    await state.update_data(edit_pkg_id=int(callback.data.split(":")[1]))
    await callback.message.edit_text("Send the new inclusions text:")
    await callback.answer()


@router.message(AdminStates.edit_pkg_inclusions)
async def save_pkg_inc(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    text = (message.text or "").strip()
    if not text or len(escape(text)) > 1500:
        await message.answer("Inclusions must be non-empty and no more than 1,500 rendered characters.")
        return
    result = await session.execute(select(Package).where(Package.id == data.get("edit_pkg_id")))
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
    await state.set_state(AdminStates.edit_pkg_duration)
    await state.update_data(edit_pkg_id=int(callback.data.split(":")[1]))
    await callback.message.edit_text("Send the new duration/quantity label (e.g. 30s video / 5 posts):")
    await callback.answer()


@router.message(AdminStates.edit_pkg_duration)
async def save_pkg_dur(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    text = (message.text or "").strip()
    if len(text) > 100:
        await message.answer("Duration/quantity label must be 100 characters or fewer.")
        return
    result = await session.execute(select(Package).where(Package.id == data.get("edit_pkg_id")))
    pkg = result.scalar_one_or_none()
    if not pkg:
        await message.answer("Package not found.")
        await state.clear()
        return
    pkg.duration_or_qty = text or None
    await session.commit()
    await state.clear()
    await message.answer("Duration/qty updated.")


@router.callback_query(F.data == "admin:add_package")
async def add_package_start(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    result = await session.execute(
        select(Service).where(Service.is_active.is_(True)).order_by(Service.sort_order)
    )
    services = list(result.scalars().all())
    if not services:
        await callback.answer("No services available. Seed data first.", show_alert=True)
        return
    builder = InlineKeyboardBuilder()
    for s in services:
        builder.row(InlineKeyboardButton(text=s.name, callback_data=f"add_pkg_svc:{s.id}"))
    builder.row(InlineKeyboardButton(text="« Cancel", callback_data="admin:packages"))
    await state.set_state(AdminStates.add_pkg_service)
    await callback.message.edit_text(
        "<b>Add Package</b>\n\nSelect the service this package belongs to:",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(AdminStates.add_pkg_service, F.data.startswith("add_pkg_svc:"))
async def add_pkg_choose_service(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(add_service_id=int(callback.data.split(":")[1]))
    await state.set_state(AdminStates.add_pkg_name)
    await callback.message.edit_text("Send the package name (e.g. Standard, 50 Callouts):")
    await callback.answer()


@router.message(AdminStates.add_pkg_name)
async def add_pkg_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if len(name) < 2 or len(name) > 200 or len(escape(name)) > 500:
        await message.answer("Name must be 2–200 characters and safe to display.")
        return
    code = name.lower().replace(" ", "_")[:40]
    await state.update_data(add_pkg_name=name, add_pkg_code=code)
    await state.set_state(AdminStates.add_pkg_price)
    await message.answer("Send the price in SOL (e.g. 3 or 5.5):")


@router.message(AdminStates.add_pkg_price)
async def add_pkg_price(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    try:
        price = Decimal(raw)
        if not price.is_finite() or price <= 0 or price >= Decimal("1000000000") or max(0, -price.as_tuple().exponent) > 9:
            raise InvalidOperation
    except Exception:
        await message.answer("Invalid price. Send a positive number.")
        return
    await state.update_data(add_pkg_price=str(price))
    await state.set_state(AdminStates.add_pkg_inclusions)
    await message.answer("Send the inclusions text (what the package includes):")


@router.message(AdminStates.add_pkg_inclusions)
async def add_pkg_inclusions(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text or len(escape(text)) > 1500:
        await message.answer("Inclusions must be non-empty and no more than 1,500 rendered characters.")
        return
    await state.update_data(add_pkg_inclusions=text)
    await state.set_state(AdminStates.add_pkg_duration)
    await message.answer("Send duration/quantity label (e.g. 30s video / 5 posts). Or send - to skip:")


@router.message(AdminStates.add_pkg_duration)
async def add_pkg_finish(message: Message, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    dur = (message.text or "").strip()
    if dur != "-" and len(dur) > 100:
        await message.answer("Duration/quantity label must be 100 characters or fewer.")
        return
    if dur == "-":
        dur = None
    service_id = data.get("add_service_id")
    service = await session.scalar(
        select(Service).where(Service.id == service_id, Service.is_active.is_(True))
    )
    if service is None:
        await state.clear()
        await message.answer("That service is no longer active. Start package creation again.")
        return

    name = data.get("add_pkg_name")
    base_code = data.get("add_pkg_code") or "package"
    price = Decimal(data.get("add_pkg_price"))
    inclusions = data.get("add_pkg_inclusions")
    code = base_code
    suffix = 2
    while await session.scalar(
        select(Package.id).where(Package.service_id == service_id, Package.code == code)
    ):
        suffix_text = f"_{suffix}"
        code = f"{base_code[:50 - len(suffix_text)]}{suffix_text}"
        suffix += 1

    session.add(Package(
        service_id=service_id, code=code, name=name, price_sol=price,
        inclusions=inclusions, duration_or_qty=dur, is_active=True, sort_order=99,
    ))
    await session.commit()
    await state.clear()
    pkgs = list((await session.execute(
        select(Package).order_by(Package.service_id, Package.sort_order)
    )).scalars().all())
    await message.answer(
        f"Package <b>{escape(name)}</b> created at <b>{price:g} SOL</b>.\nIt is active and visible to customers.",
        reply_markup=packages_admin_kb(pkgs),
        parse_mode="HTML",
    )


# ── FAQs ──────────────────────────────────────────────────────

@router.callback_query(F.data == "admin:faqs")
async def manage_faqs(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(select(FAQ).order_by(FAQ.sort_order))
    faqs = list(result.scalars().all())
    builder = InlineKeyboardBuilder()
    lines = ["<b>FAQs</b>\nTap to toggle publish status.\n"]
    for f in faqs:
        pub = "✓" if f.is_published else "✗"
        lines.append(f"{pub} {escape(f.question[:50])}")
        builder.row(
            InlineKeyboardButton(text=f"{pub} {f.question[:32]}", callback_data=f"faq_toggle:{f.id}"),
            InlineKeyboardButton(text="Edit", callback_data=f"faq_edit:{f.id}"),
        )
    builder.row(InlineKeyboardButton(text="+ Add FAQ", callback_data="admin:add_faq"))
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    await callback.message.edit_text(
        "\n".join(lines) if faqs else "<b>FAQs</b>\n\nNo FAQs yet.",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("faq_toggle:"))
async def toggle_faq(callback: CallbackQuery, session: AsyncSession) -> None:
    faq_id = int(callback.data.split(":")[1])
    result = await session.execute(select(FAQ).where(FAQ.id == faq_id))
    faq = result.scalar_one_or_none()
    if not faq:
        await callback.answer("Not found.", show_alert=True)
        return
    faq.is_published = not faq.is_published
    await session.commit()
    await callback.answer(f"{'Published' if faq.is_published else 'Unpublished'}")
    callback.data = "admin:faqs"
    await manage_faqs(callback, session)


@router.callback_query(F.data == "admin:add_faq")
async def add_faq_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.adding_faq_question)
    await callback.message.edit_text("Send the FAQ question:")
    await callback.answer()


@router.message(AdminStates.adding_faq_question)
async def add_faq_question(message: Message, state: FSMContext) -> None:
    q = (message.text or "").strip()
    if len(q) < 5 or len(q) > 512 or len(escape(q)) > 800:
        await message.answer("Question must be 5–512 characters and safe to display.")
        return
    await state.update_data(faq_question=q)
    await state.set_state(AdminStates.adding_faq_answer)
    await message.answer("Send the answer:")


@router.message(AdminStates.adding_faq_answer)
async def add_faq_answer(message: Message, session: AsyncSession, state: FSMContext) -> None:
    a = (message.text or "").strip()
    if len(a) < 5 or len(escape(a)) > 2500:
        await message.answer("Answer must be at least 5 characters and no more than 2,500 rendered characters.")
        return
    data = await state.get_data()
    count = await session.scalar(select(sqlfunc.count(FAQ.id))) or 0
    session.add(FAQ(question=data.get("faq_question"), answer=a, is_published=True, sort_order=count + 1))
    await session.commit()
    await state.clear()
    await message.answer(f"FAQ added and published.\n<b>Q:</b> {escape(str(data.get('faq_question') or ''))}", parse_mode="HTML")


# ── Documents ─────────────────────────────────────────────────

@router.callback_query(F.data == "admin:documents")
async def manage_documents(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(select(Document).order_by(Document.sort_order))
    docs = list(result.scalars().all())
    builder = InlineKeyboardBuilder()
    lines = ["<b>Documents</b>\nTap to toggle publish. Upload PDFs with the button below.\n"]
    for d in docs:
        pub = "✓" if d.is_published else "✗"
        lines.append(f"{pub} {escape(d.title[:70])}")
        builder.row(
            InlineKeyboardButton(text=f"{pub} {d.title[:32]}", callback_data=f"doc_toggle:{d.id}"),
            InlineKeyboardButton(text="Edit", callback_data=f"doc_edit:{d.id}"),
            InlineKeyboardButton(text="Replace", callback_data=f"doc_replace:{d.id}"),
        )
    builder.row(InlineKeyboardButton(text="+ Upload Document", callback_data="admin:upload_doc"))
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    await callback.message.edit_text(
        "\n".join(lines) if docs else "<b>Documents</b>\n\nNo documents yet. Upload one below.",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "admin:upload_doc")
async def upload_doc_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(AdminStates.uploading_document)
    await callback.message.edit_text(
        "Send a PDF document now.\nYou can also send a caption as the document title."
    )
    await callback.answer()


@router.callback_query(F.data.startswith("doc_replace:"))
async def replace_document_start(callback: CallbackQuery, state: FSMContext) -> None:
    doc_id = int(callback.data.split(":")[1])
    await state.clear()
    await state.update_data(replace_document_id=doc_id)
    await state.set_state(AdminStates.uploading_document)
    await callback.message.edit_text(
        "Send the replacement PDF. The existing document's publish status will be preserved."
    )
    await callback.answer()


@router.message(AdminStates.uploading_document)
async def save_uploaded_doc(message: Message, session: AsyncSession, state: FSMContext) -> None:
    doc = message.document
    if not doc:
        await message.answer("Please send a PDF document.")
        return
    if doc.mime_type != "application/pdf" and not (doc.file_name or "").lower().endswith(".pdf"):
        await message.answer("Only PDF documents are accepted.")
        return

    data = await state.get_data()
    title = (message.caption or doc.file_name or "Document").strip()[:200]
    replace_id = data.get("replace_document_id")
    if replace_id:
        existing = await session.get(Document, replace_id)
        if existing is None:
            await state.clear()
            await message.answer("Document not found.")
            return
        existing.file_id = doc.file_id
        existing.local_path = None
        if message.caption:
            existing.title = title
        await session.commit()
        await state.clear()
        await message.answer(
            f"PDF for <b>{escape(existing.title)}</b> replaced. Its publish status was preserved.",
            parse_mode="HTML",
        )
        return

    max_order = await session.scalar(select(sqlfunc.max(Document.sort_order))) or 0
    session.add(Document(title=title, file_id=doc.file_id, is_published=True, sort_order=max_order + 1))
    await session.commit()
    await state.clear()
    await message.answer(
        f"Document <b>{escape(title)}</b> uploaded and published.\nCustomers can download it from the Document Centre.",
        parse_mode="HTML",
    )

@router.callback_query(F.data.startswith("doc_toggle:"))
async def toggle_doc(callback: CallbackQuery, session: AsyncSession) -> None:
    doc_id = int(callback.data.split(":")[1])
    result = await session.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        await callback.answer("Not found.", show_alert=True)
        return
    doc.is_published = not doc.is_published
    await session.commit()
    await callback.answer(f"{'Published' if doc.is_published else 'Unpublished'}")
    callback.data = "admin:documents"
    await manage_documents(callback, session)


@router.callback_query(F.data == "admin:customers")
async def customers_list(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(
        select(User).order_by(User.created_at.desc()).limit(20)
    )
    users = list(result.scalars().all())
    builder = InlineKeyboardBuilder()
    lines = ["<b>Customer Records</b>", ""]
    for user in users:
        order_count = await session.scalar(
            select(sqlfunc.count(Order.id)).where(Order.user_id == user.id)
        ) or 0
        label = f"@{user.username}" if user.username else str(user.telegram_id)
        lines.append(f"• {escape(str(label))} — {order_count} orders")
        builder.row(
            InlineKeyboardButton(
                text=f"{str(label)[:30]} · {order_count}",
                callback_data=f"admin_customer:{user.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="Search Customer", callback_data="admin:search_customer"))
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    await callback.message.edit_text(
        "\n".join(lines) if users else "<b>Customer Records</b>\n\nNo customers yet.",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()




@router.callback_query(F.data == "admin:search_customer")
async def customer_search_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(AdminStates.searching_customer)
    await callback.message.edit_text(
        "Send a customer's Telegram ID, @username, or part of their display name:"
    )
    await callback.answer()


@router.message(AdminStates.searching_customer)
async def customer_search(message: Message, session: AsyncSession, state: FSMContext) -> None:
    term = (message.text or "").strip().lstrip("@")
    if len(term) < 2 or len(term) > 64:
        await message.answer("Enter at least 2 and no more than 64 characters.")
        return

    query = select(User)
    if term.isdigit():
        users = []
        if len(term) <= 19 and int(term) <= 9_223_372_036_854_775_807:
            result = await session.execute(
                query.where(User.telegram_id == int(term)).limit(10)
            )
            users = list(result.scalars().all())
    else:
        escaped_term = _escape_like_term(term)
        result = await session.execute(
            query.where(
                or_(
                    User.username.ilike(escaped_term, escape="\\"),
                    User.first_name.ilike(f"%{escaped_term}%", escape="\\"),
                    User.last_name.ilike(f"%{escaped_term}%", escape="\\"),
                )
            ).order_by(User.created_at.desc()).limit(10)
        )
        users = list(result.scalars().all())
    await state.clear()

    if not users:
        await message.answer("No matching customers found.", reply_markup=admin_main_kb())
        return

    builder = InlineKeyboardBuilder()
    lines = ["<b>Customer Search Results</b>", ""]
    for user in users:
        label = " ".join(part for part in (user.first_name, user.last_name) if part)
        label = label or (f"@{user.username}" if user.username else str(user.telegram_id))
        lines.append(f"• {escape(label[:70])} · <code>{user.telegram_id}</code>")
        builder.row(
            InlineKeyboardButton(
                text=f"{label[:28]} · {user.telegram_id}",
                callback_data=f"admin_customer:{user.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="« Customers", callback_data="admin:customers"))
    await message.answer(
        "\n".join(lines),
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("admin_customer:"))
async def customer_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    user_id = int(callback.data.split(":")[1])
    user = await session.get(User, user_id)
    if user is None:
        await callback.answer("Customer not found.", show_alert=True)
        return
    orders_result = await session.execute(
        select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc()).limit(10)
    )
    orders = list(orders_result.scalars().all())
    name = escape(" ".join(part for part in (user.first_name, user.last_name) if part) or "—")
    username = f"@{escape(user.username)}" if user.username else "Not set"
    lines = [
        f"<b>Customer {user.id}</b>",
        "",
        f"Name: {name}",
        f"Username: {username}",
        f"Telegram ID: <code>{user.telegram_id}</code>",
        f"Joined: {user.created_at.strftime('%Y-%m-%d') if user.created_at else '—'}",
        f"Orders shown: {len(orders)}",
        "",
        "<b>Recent orders</b>",
    ]
    for order in orders:
        lines.append(
            f"• <code>{escape(order.reference)}</code> · {order.total_sol:g} SOL · "
            f"{escape(order.status.value.replace('_', ' ').title())}"
        )
    builder = InlineKeyboardBuilder()
    for order in orders[:8]:
        builder.row(
            InlineKeyboardButton(
                text=f"Open {order.reference}",
                callback_data=f"admin_order:{order.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="« Customers", callback_data="admin:customers"))
    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "admin:invoices")
async def invoices_list(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(
        select(Invoice)
        .options(selectinload(Invoice.order).selectinload(Order.user))
        .order_by(Invoice.issued_at.desc())
        .limit(20)
    )
    invoices = list(result.scalars().all())
    builder = InlineKeyboardBuilder()
    lines = ["<b>Manage Invoices</b>", ""]
    for invoice in invoices:
        lines.append(
            f"• <code>{escape(invoice.reference)}</code> · {invoice.amount_sol:g} SOL · "
            f"{escape(invoice.status.value.replace('_', ' ').title())}"
        )
        builder.row(
            InlineKeyboardButton(
                text=f"{invoice.reference} · {invoice.amount_sol:g} SOL",
                callback_data=f"admin_invoice_record:{invoice.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    await callback.message.edit_text(
        "\n".join(lines) if invoices else "<b>Manage Invoices</b>\n\nNo invoices yet.",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_invoice_record:"))
async def invoice_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    record_id = int(callback.data.split(":")[1])
    invoice = await session.scalar(
        select(Invoice)
        .where(Invoice.id == record_id)
        .options(selectinload(Invoice.order).selectinload(Order.user))
    )
    if invoice is None:
        invoice = await session.scalar(
            select(Invoice)
            .where(Invoice.order_id == record_id)
            .options(selectinload(Invoice.order).selectinload(Order.user))
        )
    if invoice is None:
        await callback.answer("Invoice not found.", show_alert=True)
        return
    order = invoice.order
    user = order.user
    text = (
        f"<b>Invoice {escape(invoice.reference)}</b>\n\n"
        f"Order: <code>{escape(order.reference)}</code>\n"
        f"Customer: @{escape(str(user.username or user.telegram_id))}\n"
        f"Project: {escape(order.project_name[:100])}\n"
        f"Amount: <b>{invoice.amount_sol:g} SOL</b>\n"
        f"Payment status: {escape(invoice.status.value.replace('_', ' ').title())}\n"
        f"Wallet: <code>{escape(invoice.payment_wallet)}</code>\n"
        f"Issued: {invoice.issued_at.strftime('%Y-%m-%d %H:%M UTC') if invoice.issued_at else '—'}\n"
        f"Paid at: {invoice.paid_at.strftime('%Y-%m-%d %H:%M UTC') if invoice.paid_at else '—'}"
    )
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Open Order", callback_data=f"admin_order:{order.id}"))
    builder.row(InlineKeyboardButton(text="« Invoices", callback_data="admin:invoices"))
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    try:
        pdf_bytes = InvoiceService(session).generate_pdf(order, invoice)
        await callback.message.answer_document(
            BufferedInputFile(pdf_bytes, filename=f"{invoice.reference}.pdf"),
            caption=f"Invoice {invoice.reference}",
        )
    except Exception:
        await callback.message.answer("Invoice details are available above. PDF generation is temporarily unavailable.")
    await callback.answer()


@router.callback_query(F.data == "admin:payments")
async def payments_shortcut(callback: CallbackQuery, session: AsyncSession) -> None:
    from bot.handlers.admin.orders import list_orders
    callback.data = "admin:orders"
    await list_orders(callback, session)


@router.callback_query(F.data.startswith("faq_edit:"))
async def faq_edit_menu(callback: CallbackQuery) -> None:
    faq_id = int(callback.data.split(":")[1])
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Edit Question", callback_data=f"faq_edit_question:{faq_id}"))
    builder.row(InlineKeyboardButton(text="Edit Answer", callback_data=f"faq_edit_answer:{faq_id}"))
    builder.row(InlineKeyboardButton(text="« Back", callback_data="admin:faqs"))
    await callback.message.edit_text("Choose the FAQ field to edit:", reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(F.data.startswith("faq_edit_question:"))
async def faq_edit_question_start(callback: CallbackQuery, state: FSMContext) -> None:
    faq_id = int(callback.data.split(":")[1])
    await state.update_data(edit_faq_id=faq_id)
    await state.set_state(AdminStates.editing_faq_question)
    await callback.message.edit_text("Send the replacement FAQ question:")
    await callback.answer()


@router.message(AdminStates.editing_faq_question)
async def faq_edit_question_save(message: Message, session: AsyncSession, state: FSMContext) -> None:
    question = (message.text or "").strip()
    if len(question) < 5 or len(question) > 512 or len(escape(question)) > 800:
        await message.answer("Question must be 5–512 characters and safe to display.")
        return
    data = await state.get_data()
    faq = await session.get(FAQ, data.get("edit_faq_id"))
    if faq is None:
        await state.clear()
        await message.answer("FAQ not found.")
        return
    faq.question = question
    await session.commit()
    await state.clear()
    await message.answer("FAQ question updated.")


@router.callback_query(F.data.startswith("faq_edit_answer:"))
async def faq_edit_answer_start(callback: CallbackQuery, state: FSMContext) -> None:
    faq_id = int(callback.data.split(":")[1])
    await state.update_data(edit_faq_id=faq_id)
    await state.set_state(AdminStates.editing_faq_answer)
    await callback.message.edit_text("Send the replacement FAQ answer:")
    await callback.answer()


@router.message(AdminStates.editing_faq_answer)
async def faq_edit_answer_save(message: Message, session: AsyncSession, state: FSMContext) -> None:
    answer = (message.text or "").strip()
    if len(answer) < 5 or len(escape(answer)) > 2500:
        await message.answer("Answer must be at least 5 characters and no more than 2,500 rendered characters.")
        return
    data = await state.get_data()
    faq = await session.get(FAQ, data.get("edit_faq_id"))
    if faq is None:
        await state.clear()
        await message.answer("FAQ not found.")
        return
    faq.answer = answer
    await session.commit()
    await state.clear()
    await message.answer("FAQ answer updated.")


@router.callback_query(F.data.startswith("doc_edit:"))
async def document_edit_start(callback: CallbackQuery, state: FSMContext) -> None:
    doc_id = int(callback.data.split(":")[1])
    await state.update_data(edit_document_id=doc_id)
    await state.set_state(AdminStates.editing_document_title)
    await callback.message.edit_text("Send the replacement document title (max 200 characters):")
    await callback.answer()


@router.message(AdminStates.editing_document_title)
async def document_edit_save(message: Message, session: AsyncSession, state: FSMContext) -> None:
    title = (message.text or "").strip()
    if not title or len(title) > 200 or len(escape(title)) > 800:
        await message.answer("Document title must be 1–200 characters and safe to display.")
        return
    data = await state.get_data()
    document = await session.get(Document, data.get("edit_document_id"))
    if document is None:
        await state.clear()
        await message.answer("Document not found.")
        return
    document.title = title
    await session.commit()
    await state.clear()
    await message.answer(f"Document title updated to <b>{escape(title)}</b>.", parse_mode="HTML")


@router.callback_query(F.data.startswith("admin_invoice_order:"))
async def invoice_for_order(callback: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(callback.data.split(":")[1])
    invoice_id = await session.scalar(
        select(Invoice.id).where(Invoice.order_id == order_id)
    )
    if invoice_id is None:
        await callback.answer("Invoice not found.", show_alert=True)
        return
    callback.data = f"admin_invoice:{invoice_id}"
    await invoice_detail(callback, session)
