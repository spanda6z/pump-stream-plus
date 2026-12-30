"""Customer-facing inline keyboards — professional branded layout."""

from typing import List

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.db.models import Package, Service, Order, FAQ, Document


SERVICE_EMOJI = {
    "takes": "🎬",
    "callouts": "📢",
    "livestream": "🔴",
}


def main_menu_kb() -> InlineKeyboardMarkup:
    """Mixed layout: primary CTA full-width, secondary in pairs."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🛒  Place an Order", callback_data="menu:order")
    )
    builder.row(
        InlineKeyboardButton(text="📋  My Orders", callback_data="menu:my_orders"),
        InlineKeyboardButton(text="🧭  Our Services", callback_data="menu:services"),
    )
    builder.row(
        InlineKeyboardButton(text="👤  My Account", callback_data="menu:account"),
        InlineKeyboardButton(text="💬  Support", callback_data="menu:support"),
    )
    builder.row(
        InlineKeyboardButton(text="📣  Announcements", callback_data="menu:announcements"),
        InlineKeyboardButton(text="❓  FAQ", callback_data="menu:faq"),
    )
    builder.row(
        InlineKeyboardButton(text="📄  Documents", callback_data="menu:documents"),
    )
    return builder.as_markup()


def services_kb(services: List[Service]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for s in services:
        if s.is_active:
            emoji = SERVICE_EMOJI.get(s.code, "✨")
            builder.row(
                InlineKeyboardButton(
                    text=f"{emoji}  {s.name}",
                    callback_data=f"service:{s.id}",
                )
            )
    builder.row(
        InlineKeyboardButton(text="«  Main Menu", callback_data="menu:main")
    )
    return builder.as_markup()


def packages_kb(packages: List[Package], service_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for p in packages:
        if p.is_active:
            price = f"{p.price_sol:g}"
            label = f"💎  {p.name}  ·  {price} SOL"
            builder.row(
                InlineKeyboardButton(
                    text=label,
                    callback_data=f"package:{p.id}",
                )
            )
    builder.row(
        InlineKeyboardButton(text="«  Back", callback_data="menu:order")
    )
    return builder.as_markup()


def order_review_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅  Confirm Order", callback_data="order:confirm"),
    )
    builder.row(
        InlineKeyboardButton(text="✏️  Edit Details", callback_data="order:edit"),
        InlineKeyboardButton(text="✕  Cancel", callback_data="order:cancel"),
    )
    return builder.as_markup()


def my_orders_kb(orders: List[Order]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    status_icon = {
        "order_recorded": "📝",
        "awaiting_confirmation": "⏳",
        "ready_for_admin_handling": "📌",
        "in_progress": "🔄",
        "completed": "✅",
        "cancelled": "✕",
    }
    for order in orders[:20]:
        icon = status_icon.get(order.status.value, "•")
        status = order.status.value.replace("_", " ").title()
        builder.row(
            InlineKeyboardButton(
                text=f"{icon}  {order.reference}  ·  {status}",
                callback_data=f"myorder:{order.id}",
            )
        )
    builder.row(
        InlineKeyboardButton(text="«  Main Menu", callback_data="menu:main")
    )
    return builder.as_markup()


def order_detail_kb(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🧾  View Invoice", callback_data=f"invoice:{order_id}")
    )
    builder.row(
        InlineKeyboardButton(text="«  My Orders", callback_data="menu:my_orders"),
        InlineKeyboardButton(text="🏠  Main Menu", callback_data="menu:main"),
    )
    return builder.as_markup()


def support_kb(support_username: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if support_username:
        builder.row(
            InlineKeyboardButton(
                text="👤  Contact Admin",
                url=f"https://t.me/{support_username.lstrip('@')}",
            )
        )
    builder.row(
        InlineKeyboardButton(text="📦  Order Help", callback_data="support:order"),
        InlineKeyboardButton(text="💳  Payment Help", callback_data="support:payment"),
    )
    builder.row(
        InlineKeyboardButton(text="📋  Package Info", callback_data="support:package"),
    )
    builder.row(
        InlineKeyboardButton(text="«  Main Menu", callback_data="menu:main")
    )
    return builder.as_markup()


def faq_list_kb(faqs: List[FAQ]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for f in faqs:
        if f.is_published:
            q = f.question[:52] + ("…" if len(f.question) > 52 else "")
            builder.row(
                InlineKeyboardButton(
                    text=f"▫️  {q}",
                    callback_data=f"faq:{f.id}",
                )
            )
    builder.row(
        InlineKeyboardButton(text="«  Main Menu", callback_data="menu:main")
    )
    return builder.as_markup()


def documents_kb(docs: List[Document]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for d in docs:
        if d.is_published and (d.file_id or d.local_path):
            builder.row(
                InlineKeyboardButton(
                    text=f"📄  {d.title}",
                    callback_data=f"doc:{d.id}",
                )
            )
    builder.row(
        InlineKeyboardButton(text="«  Main Menu", callback_data="menu:main")
    )
    return builder.as_markup()


def back_to_main_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="«  Main Menu", callback_data="menu:main")
    )
    return builder.as_markup()


def cancel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✕  Cancel", callback_data="order:cancel")
    )
    return builder.as_markup()


def announcements_kb(announcements) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for announcement in announcements:
        title = announcement.title[:55] + ("…" if len(announcement.title) > 55 else "")
        builder.row(
            InlineKeyboardButton(
                text=f"📣  {title}",
                callback_data=f"announcement:{announcement.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="«  Main Menu", callback_data="menu:main"))
    return builder.as_markup()
