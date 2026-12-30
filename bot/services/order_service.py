"""Order creation, reference generation, and status management."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional
from uuid import uuid4

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError

from bot.db.models import (
    Order,
    OrderStatus,
    PaymentStatus,
    OrderStatusHistory,
    PaymentStatusHistory,
    User,
    Package,
    Service,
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

    async def create_order(
        self,
        user: User,
        package: Package,
        project_name: str,
        token_ticker: str,
        pump_fun_url: str,
        contact_username: Optional[str],
        extra_data: Optional[str],
        submission_key: str,
        expected_price: Decimal,
    ) -> tuple[Order, bool]:
        existing = await self.session.scalar(
            select(Order).where(Order.submission_key == submission_key)
        )
        if existing is not None:
            if existing.user_id != user.id:
                raise ValueError("Order submission key does not belong to this customer.")
            return existing, False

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
        # Lock the parent service as well so an admin deactivation cannot race
        # the final order confirmation check.
        service = await self.session.scalar(
            select(Service)
            .where(Service.id == package.service_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if service is None or not service.is_active:
            raise ValueError("This service is no longer available.")
        if package.price_sol != expected_price:
            raise ValueError("The package price has changed. Please restart your order and review the updated price.")

        # Recheck after the package lock so concurrent duplicate callbacks
        # serialize before attempting the unique submission key.
        existing = await self.session.scalar(
            select(Order).where(Order.submission_key == submission_key)
        )
        if existing is not None:
            if existing.user_id != user.id:
                raise ValueError("Order submission key does not belong to this customer.")
            return existing, False

        settings = SettingsService(self.session)
        prefix = await settings.get_invoice_prefix()
        order = Order(
            # Temporary unique value avoids collisions when two customers order concurrently.
            reference=f"T-{uuid4().hex[:24]}",
            user_id=user.id,
            package_id=package.id,
            submission_key=submission_key,
            service_code_snapshot=service.code,
            service_name_snapshot=service.name,
            package_code_snapshot=package.code,
            package_name_snapshot=package.name,
            package_inclusions_snapshot=package.inclusions,
            package_duration_snapshot=package.duration_or_qty,
            project_name=project_name,
            token_ticker=token_ticker.upper(),
            pump_fun_url=pump_fun_url,
            contact_username=contact_username,
            extra_data=extra_data,
            status=OrderStatus.ORDER_RECORDED,
            payment_status=PaymentStatus.AWAITING_PAYMENT,
            total_sol=package.price_sol,
        )
        try:
            async with self.session.begin_nested():
                self.session.add(order)
                await self.session.flush()
        except IntegrityError:
            existing = await self.session.scalar(
                select(Order).where(Order.submission_key == submission_key)
            )
            if existing is not None and existing.user_id == user.id:
                return existing, False
            raise

        order.reference = f"{prefix}-{order.id:06d}"
        await self.session.flush()

        self.session.add(
            OrderStatusHistory(
                order_id=order.id,
                previous_status=None,
                new_status=OrderStatus.ORDER_RECORDED.value,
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
        return order, True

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
        if order.status == new_status:
            return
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
        if order.payment_status == new_status:
            return
        order.payment_status = new_status
        if order.invoice:
            order.invoice.status = new_status
            order.invoice.paid_at = (
                datetime.now(timezone.utc)
                if new_status == PaymentStatus.PAYMENT_CONFIRMED
                else None
            )
        self.session.add(
            PaymentStatusHistory(
                order_id=order.id,
                previous_status=prev,
                new_status=new_status.value,
                admin_telegram_id=admin_telegram_id,
                note=note,
            )
        )
        # Payment and fulfilment are independent workflows. Confirming funds
        # must not silently advance the order/fulfilment status.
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
        recorded = await self.session.scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.ORDER_RECORDED)
        ) or 0
        awaiting_confirmation = await self.session.scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.AWAITING_CONFIRMATION)
        ) or 0
        ready = await self.session.scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.READY_FOR_ADMIN_HANDLING)
        ) or 0
        in_progress = await self.session.scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.IN_PROGRESS)
        ) or 0
        completed = await self.session.scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.COMPLETED)
        ) or 0
        cancelled = await self.session.scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.CANCELLED)
        ) or 0
        return {
            "total": total,
            "recorded": recorded,
            "awaiting_confirmation": awaiting_confirmation,
            "ready_for_admin_handling": ready,
            "in_progress": in_progress,
            "completed": completed,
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
