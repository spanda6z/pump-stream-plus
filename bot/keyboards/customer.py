"""Customer-facing inline keyboards with a compact premium layout."""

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
    """Mixed two-column navigation with prominent ordering actions."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🛒 Place an Order", callback_data="menu:order"),
        InlineKeyboardButton(text="📦 My Orders", callback_data="menu:my_orders"),
    )
    builder.row(
        InlineKeyboardButton(text="✨ Our Services", callback_data="menu:order"),
        InlineKeyboardButton(text="👤 My Account", callback_data="menu:account"),
    )
    builder.row(
        InlineKeyboardButton(text="👨‍💻 Admin Support", callback_data="menu:support"),
        InlineKeyboardButton(text="❓ FAQ", callback_data="menu:faq"),
    )
    builder.row(
        InlineKeyboardButton(text="📄 Documents", callback_data="menu:documents"),
        InlineKeyboardButton(text="📢 Announcements", callback_data="menu:announcements"),
    )
    return builder.as_markup()


def services_kb(services: List[Service]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    active = [s for s in services if s.is_active]
    for index in range(0, len(active), 2):
        row = []
        for service in active[index:index + 2]:
            emoji = SERVICE_EMOJI.get(service.code, "✨")
            row.append(InlineKeyboardButton(
                text=f"{emoji} {service.name}",
                callback_data=f"service:{service.id}",
            ))
        builder.row(*row)
    builder.row(InlineKeyboardButton(text="« Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def packages_kb(packages: List[Package], service_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    active = [p for p in packages if p.is_active]
    for index in range(0, len(active), 2):
        row = []
        for package in active[index:index + 2]:
            price = f"{package.price_sol:g}"
            label = f"{package.name} · {price} SOL"
            row.append(InlineKeyboardButton(
                text=label,
                callback_data=f"package:{package.id}",
            ))
        builder.row(*row)
    builder.row(InlineKeyboardButton(text="« Back to Services", callback_data="menu:order"))
    builder.row(InlineKeyboardButton(text="⌂ Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def order_review_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Confirm Order", callback_data="order:confirm"))
    builder.row(
        InlineKeyboardButton(text="✏️ Edit Details", callback_data="order:edit"),
        InlineKeyboardButton(text="✕ Cancel", callback_data="order:cancel"),
    )
    return builder.as_markup()


def my_orders_kb(orders: List[Order]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    status_icon = {
        "awaiting_payment": "⏳",
        "payment_under_review": "🔎",
        "payment_confirmed": "✅",
    }
    for order in orders[:20]:
        icon = status_icon.get(order.payment_status.value, "•")
        status = order.payment_status.value.replace("_", " ").title()
        builder.row(InlineKeyboardButton(
            text=f"{icon} {order.reference} · {status}",
            callback_data=f"myorder:{order.id}",
        ))
    builder.row(InlineKeyboardButton(text="« Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def order_detail_kb(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🧾 View Invoice", callback_data=f"invoice:{order_id}"))
    builder.row(
        InlineKeyboardButton(text="« My Orders", callback_data="menu:my_orders"),
        InlineKeyboardButton(text="⌂ Main Menu", callback_data="menu:main"),
    )
    return builder.as_markup()


def support_kb(support_username: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if support_username:
        builder.row(InlineKeyboardButton(
            text="👤 Contact Admin",
            url=f"https://t.me/{support_username.lstrip('@')}",
        ))
    builder.row(
        InlineKeyboardButton(text="📦 Order Help", callback_data="support:order"),
        InlineKeyboardButton(text="💳 Payment Help", callback_data="support:payment"),
    )
    builder.row(InlineKeyboardButton(text="📋 Package Info", callback_data="support:package"))
    builder.row(InlineKeyboardButton(text="« Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def faq_list_kb(faqs: List[FAQ]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for faq in faqs:
        if faq.is_published:
            question = faq.question[:52] + ("…" if len(faq.question) > 52 else "")
            builder.row(InlineKeyboardButton(
                text=f"▫️ {question}",
                callback_data=f"faq:{faq.id}",
            ))
    builder.row(InlineKeyboardButton(text="« Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def documents_kb(docs: List[Document]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for document in docs:
        if document.is_published and (document.file_id or document.local_path):
            builder.row(InlineKeyboardButton(
                text=f"📄 {document.title}",
                callback_data=f"doc:{document.id}",
            ))
    builder.row(InlineKeyboardButton(text="« Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def back_to_main_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="« Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def cancel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✕ Cancel", callback_data="order:cancel"))
    return builder.as_markup()
