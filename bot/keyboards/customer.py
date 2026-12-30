"""Customer-facing inline keyboards."""

from typing import List, Optional

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.db.models import Package, Service, Order, FAQ, Document


def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Place an Order", callback_data="menu:order"))
    builder.row(InlineKeyboardButton(text="My Orders", callback_data="menu:my_orders"))
    builder.row(InlineKeyboardButton(text="Admin Support", callback_data="menu:support"))
    builder.row(InlineKeyboardButton(text="FAQ", callback_data="menu:faq"))
    builder.row(InlineKeyboardButton(text="Documents", callback_data="menu:documents"))
    return builder.as_markup()


def services_kb(services: List[Service]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for s in services:
        if s.is_active:
            builder.row(
                InlineKeyboardButton(
                    text=s.name,
                    callback_data=f"service:{s.id}",
                )
            )
    builder.row(InlineKeyboardButton(text="« Back to Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def packages_kb(packages: List[Package], service_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for p in packages:
        if p.is_active:
            price = f"{p.price_sol:g}"
            label = f"{p.name} — {price} SOL"
            builder.row(
                InlineKeyboardButton(
                    text=label,
                    callback_data=f"package:{p.id}",
                )
            )
    builder.row(InlineKeyboardButton(text="« Back", callback_data="menu:order"))
    return builder.as_markup()


def order_review_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Confirm Order", callback_data="order:confirm"),
        InlineKeyboardButton(text="Edit Details", callback_data="order:edit"),
    )
    builder.row(InlineKeyboardButton(text="Cancel Order", callback_data="order:cancel"))
    return builder.as_markup()


def my_orders_kb(orders: List[Order]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for o in orders[:20]:
        status = o.payment_status.value.replace("_", " ").title()
        builder.row(
            InlineKeyboardButton(
                text=f"{o.reference} · {status}",
                callback_data=f"myorder:{o.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="« Back to Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def order_detail_kb(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="View Invoice", callback_data=f"invoice:{order_id}"))
    builder.row(InlineKeyboardButton(text="« My Orders", callback_data="menu:my_orders"))
    builder.row(InlineKeyboardButton(text="« Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def support_kb(support_username: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if support_username:
        builder.row(
            InlineKeyboardButton(
                text="Contact Admin",
                url=f"https://t.me/{support_username.lstrip('@')}",
            )
        )
    builder.row(InlineKeyboardButton(text="Order Assistance", callback_data="support:order"))
    builder.row(InlineKeyboardButton(text="Payment Assistance", callback_data="support:payment"))
    builder.row(InlineKeyboardButton(text="Package Enquiries", callback_data="support:package"))
    builder.row(InlineKeyboardButton(text="« Back to Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def faq_list_kb(faqs: List[FAQ]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for f in faqs:
        if f.is_published:
            builder.row(
                InlineKeyboardButton(
                    text=f.question[:60] + ("…" if len(f.question) > 60 else ""),
                    callback_data=f"faq:{f.id}",
                )
            )
    builder.row(InlineKeyboardButton(text="« Back to Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def documents_kb(docs: List[Document]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for d in docs:
        if d.is_published and (d.file_id or d.local_path):
            builder.row(
                InlineKeyboardButton(
                    text=d.title,
                    callback_data=f"doc:{d.id}",
                )
            )
    builder.row(InlineKeyboardButton(text="« Back to Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def back_to_main_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="« Main Menu", callback_data="menu:main"))
    return builder.as_markup()


def cancel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Cancel", callback_data="order:cancel"))
    return builder.as_markup()
