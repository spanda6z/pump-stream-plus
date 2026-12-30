"""Order creation, reference generation, and status management."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import uuid4

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.db.models import (
    Order,
    OrderStatus,
    PaymentStatus,
    OrderStatusHistory,
    PaymentStatusHistory,
    User,
    Package,
    Invoice,
)
from bot.services.settings_service import SettingsService


class OrderService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_user(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> User:
        result = await self.session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        if user:
            if username is not None:
                user.username = username
            if first_name is not None:
                user.first_name = first_name
            if last_name is not None:
                user.last_name = last_name
            return user

        user = User(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def generate_reference(self) -> str:
        settings = SettingsService(self.session)
        prefix = await settings.get_invoice_prefix()
        result = await self.session.execute(select(func.count(Order.id)))
        count = result.scalar() or 0
        next_num = count + 1
        return f"{prefix}-{next_num:06d}"

    async def create_order(
        self,
        user: User,
        package: Package,
        project_name: str,
        token_ticker: str,
        pump_fun_url: str,
        contact_username: Optional[str],
        extra_data: Optional[str],
        total_sol: Decimal,
    ) -> Order:
        # Lock and refresh the catalogue row at confirmation time. The price and
        # availability must come from the database, not an earlier FSM selection.
        package_result = await self.session.execute(
            select(Package)
            .where(Package.id == package.id)
            .options(selectinload(Package.service))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        package = package_result.scalar_one_or_none()
        if package is None or not package.is_active:
            raise ValueError("This package is no longer available.")

        settings = SettingsService(self.session)
        prefix = await settings.get_invoice_prefix()
        order = Order(
            # Temporary unique value avoids collisions when two customers order concurrently.
            reference=f"{prefix}-NEW-{uuid4().hex}",
            user_id=user.id,
            package_id=package.id,
            service_code_snapshot=package.service.code if package.service else "",
            service_name_snapshot=package.service.name if package.service else "Service",
            package_code_snapshot=package.code,
            package_name_snapshot=package.name,
            package_inclusions_snapshot=package.inclusions,
            package_duration_snapshot=package.duration_or_qty,
            project_name=project_name,
            token_ticker=token_ticker.upper(),
            pump_fun_url=pump_fun_url,
            contact_username=contact_username,
            extra_data=extra_data,
            status=OrderStatus.AWAITING_PAYMENT,
            payment_status=PaymentStatus.AWAITING_PAYMENT,
            total_sol=package.price_sol,
        )
        self.session.add(order)
        await self.session.flush()
        order.reference = f"{prefix}-{order.id:06d}"
        await self.session.flush()

        self.session.add(
            OrderStatusHistory(
                order_id=order.id,
                previous_status=None,
                new_status=OrderStatus.AWAITING_PAYMENT.value,
                admin_telegram_id=None,
                note="Order created",
            )
        )
        self.session.add(
            PaymentStatusHistory(
                order_id=order.id,
                previous_status=None,
                new_status=PaymentStatus.AWAITING_PAYMENT.value,
                admin_telegram_id=None,
                note="Invoice issued",
            )
        )
        await self.session.flush()
        return order

    async def get_user_orders(self, telegram_id: int) -> List[Order]:
        result = await self.session.execute(
            select(Order)
            .join(User)
            .where(User.telegram_id == telegram_id)
            .options(selectinload(Order.package).selectinload(Package.service))
            .order_by(Order.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_order_by_id(self, order_id: int, telegram_id: Optional[int] = None) -> Optional[Order]:
        q = (
            select(Order)
            .where(Order.id == order_id)
            .options(
                selectinload(Order.package).selectinload(Package.service),
                selectinload(Order.user),
                selectinload(Order.invoice),
            )
        )
        if telegram_id is not None:
            q = q.join(User).where(User.telegram_id == telegram_id)
        result = await self.session.execute(q)
        return result.scalar_one_or_none()

    async def get_order_by_reference(self, reference: str) -> Optional[Order]:
        result = await self.session.execute(
            select(Order)
            .where(Order.reference == reference)
            .options(
                selectinload(Order.package).selectinload(Package.service),
                selectinload(Order.user),
                selectinload(Order.invoice),
            )
        )
        return result.scalar_one_or_none()

    async def update_order_status(
        self,
        order: Order,
        new_status: OrderStatus,
        admin_telegram_id: int,
        note: Optional[str] = None,
    ) -> None:
        prev = order.status.value
        order.status = new_status
        self.session.add(
            OrderStatusHistory(
                order_id=order.id,
                previous_status=prev,
                new_status=new_status.value,
                admin_telegram_id=admin_telegram_id,
                note=note,
            )
        )
        await self.session.flush()

    async def update_payment_status(
        self,
        order: Order,
        new_status: PaymentStatus,
        admin_telegram_id: int,
        note: Optional[str] = None,
    ) -> None:
        prev = order.payment_status.value
        order.payment_status = new_status
        if order.invoice:
            order.invoice.status = new_status
            if new_status == PaymentStatus.PAYMENT_CONFIRMED:
                order.invoice.paid_at = datetime.utcnow()
        self.session.add(
            PaymentStatusHistory(
                order_id=order.id,
                previous_status=prev,
                new_status=new_status.value,
                admin_telegram_id=admin_telegram_id,
                note=note,
            )
        )
        if new_status == PaymentStatus.PAYMENT_CONFIRMED and order.status == OrderStatus.AWAITING_PAYMENT:
            await self.update_order_status(
                order, OrderStatus.PAYMENT_CONFIRMED, admin_telegram_id, "Payment confirmed"
            )
        await self.session.flush()

    async def get_dashboard_stats(self) -> dict:
        total = await self.session.scalar(select(func.count(Order.id))) or 0
        awaiting = await self.session.scalar(
            select(func.count(Order.id)).where(
                Order.payment_status == PaymentStatus.AWAITING_PAYMENT
            )
        ) or 0
        under_review = await self.session.scalar(
            select(func.count(Order.id)).where(
                Order.payment_status == PaymentStatus.PAYMENT_UNDER_REVIEW
            )
        ) or 0
        confirmed = await self.session.scalar(
            select(func.count(Order.id)).where(
                Order.payment_status == PaymentStatus.PAYMENT_CONFIRMED
            )
        ) or 0
        cancelled = await self.session.scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.CANCELLED)
        ) or 0
        return {
            "total": total,
            "awaiting_payment": awaiting,
            "under_review": under_review,
            "confirmed": confirmed,
            "cancelled": cancelled,
        }

    async def list_orders(self, limit: int = 20, offset: int = 0) -> List[Order]:
        result = await self.session.execute(
            select(Order)
            .options(
                selectinload(Order.package),
                selectinload(Order.user),
            )
            .order_by(Order.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())
