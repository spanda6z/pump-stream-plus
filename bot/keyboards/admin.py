"""Admin panel inline keyboards."""

from typing import List

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.db.models import Order, Package, OrderStatus, PaymentStatus

ADMIN_ORDER_STATUSES = (
    OrderStatus.ORDER_RECORDED,
    OrderStatus.AWAITING_CONFIRMATION,
    OrderStatus.READY_FOR_ADMIN_HANDLING,
    OrderStatus.IN_PROGRESS,
    OrderStatus.COMPLETED,
    OrderStatus.CANCELLED,
)


def admin_main_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Dashboard Overview", callback_data="admin:dashboard"))
    builder.row(InlineKeyboardButton(text="Manage Orders", callback_data="admin:orders"))
    builder.row(InlineKeyboardButton(text="Customer Records", callback_data="admin:customers"))
    builder.row(InlineKeyboardButton(text="Manage Invoices", callback_data="admin:invoices"))
    builder.row(InlineKeyboardButton(text="Update Payment Status", callback_data="admin:payments"))
    builder.row(InlineKeyboardButton(text="Manage Services", callback_data="admin:services"))
    builder.row(InlineKeyboardButton(text="Manage Packages", callback_data="admin:packages"))
    builder.row(InlineKeyboardButton(text="Manage Documents", callback_data="admin:documents"))
    builder.row(InlineKeyboardButton(text="Manage FAQs", callback_data="admin:faqs"))
    builder.row(InlineKeyboardButton(text="Manage Announcements", callback_data="admin:announcements"))
    builder.row(InlineKeyboardButton(text="Manage Welcome Banners", callback_data="admin:banners"))
    builder.row(InlineKeyboardButton(text="Broadcast Messages", callback_data="admin:broadcast"))
    builder.row(InlineKeyboardButton(text="Bot Settings", callback_data="admin:settings"))
    builder.row(InlineKeyboardButton(text="« Exit Admin", callback_data="menu:main"))
    return builder.as_markup()


def admin_orders_kb(orders: List[Order], page: int = 0) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for o in orders:
        status = o.status.value.replace("_", " ").title()
        builder.row(
            InlineKeyboardButton(
                text=f"{o.reference} · {status}",
                callback_data=f"admin_order:{o.id}",
            )
        )
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="« Prev", callback_data=f"admin:orders:{page-1}"))
    nav.append(InlineKeyboardButton(text="Refresh", callback_data="admin:orders"))
    nav.append(InlineKeyboardButton(text="Next »", callback_data=f"admin:orders:{page+1}"))
    builder.row(*nav)
    builder.row(InlineKeyboardButton(text="Search by Ref", callback_data="admin:search_order"))
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    return builder.as_markup()


def admin_order_actions_kb(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Update Order Status", callback_data=f"admin_status:{order_id}"),
        InlineKeyboardButton(text="Update Payment", callback_data=f"admin_pay:{order_id}"),
    )
    builder.row(InlineKeyboardButton(text="Add Internal Note", callback_data=f"admin_note:{order_id}"))
    builder.row(InlineKeyboardButton(text="View Invoice", callback_data=f"admin_invoice_order:{order_id}"))
    builder.row(InlineKeyboardButton(text="« Orders", callback_data="admin:orders"))
    return builder.as_markup()


def package_edit_kb(package_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Edit Name", callback_data=f"pkg_edit_name:{package_id}"))
    builder.row(InlineKeyboardButton(text="Edit Price (SOL)", callback_data=f"pkg_edit_price:{package_id}"))
    builder.row(InlineKeyboardButton(text="Edit Inclusions", callback_data=f"pkg_edit_inc:{package_id}"))
    builder.row(InlineKeyboardButton(text="Edit Duration/Qty", callback_data=f"pkg_edit_dur:{package_id}"))
    builder.row(InlineKeyboardButton(text="Toggle Active", callback_data=f"pkg_toggle:{package_id}"))
    builder.row(InlineKeyboardButton(text="« Packages", callback_data="admin:packages"))
    return builder.as_markup()


def payment_status_kb(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for s in PaymentStatus:
        label = s.value.replace("_", " ").title()
        builder.row(
            InlineKeyboardButton(
                text=label,
                callback_data=f"set_pay:{order_id}:{s.value}",
            )
        )
    builder.row(InlineKeyboardButton(text="« Cancel", callback_data=f"admin_order:{order_id}"))
    return builder.as_markup()


def order_status_kb(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for s in ADMIN_ORDER_STATUSES:
        label = s.value.replace("_", " ").title()
        builder.row(
            InlineKeyboardButton(
                text=label,
                callback_data=f"set_status:{order_id}:{s.value}",
            )
        )
    builder.row(InlineKeyboardButton(text="« Cancel", callback_data=f"admin_order:{order_id}"))
    return builder.as_markup()


def packages_admin_kb(packages: List[Package]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for p in packages:
        active = "✓" if p.is_active else "✗"
        builder.row(
            InlineKeyboardButton(
                text=f"{active} {p.name} ({p.price_sol:g} SOL)",
                callback_data=f"admin_pkg:{p.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="+ Add Package", callback_data="admin:add_package"))
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    return builder.as_markup()


def confirm_broadcast_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Send Broadcast", callback_data="admin:broadcast_confirm"),
        InlineKeyboardButton(text="Cancel", callback_data="admin:main"),
    )
    return builder.as_markup()
