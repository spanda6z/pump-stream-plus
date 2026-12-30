"""PostgreSQL schema smoke tests (enabled in CI after Alembic upgrade)."""

import os
import unittest
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from bot.db.models import User, Service, Package
from bot.services.order_service import OrderService
from bot.services.invoice_service import InvoiceService


@unittest.skipUnless(os.getenv("RUN_DB_TESTS") == "1", "PostgreSQL smoke tests run in CI")
class PostgreSQLSchemaTests(unittest.IsolatedAsyncioTestCase):
    async def test_migrated_schema_contains_order_and_content_tables(self):
        engine = create_async_engine(os.environ["DATABASE_URL"])
        try:
            async with engine.connect() as connection:
                tables = await connection.run_sync(
                    lambda sync_connection: set(inspect(sync_connection).get_table_names())
                )
                self.assertIn("orders", tables)
                self.assertIn("invoices", tables)
                self.assertIn("announcements", tables)
                self.assertIn("banners", tables)
                banner_indexes = await connection.run_sync(
                    lambda sync_connection: inspect(sync_connection).get_indexes("banners")
                )
                self.assertTrue(
                    any(index["name"] == "uq_banners_single_active" and index["unique"]
                        for index in banner_indexes)
                )

                columns = await connection.run_sync(
                    lambda sync_connection: {
                        column["name"]
                        for column in inspect(sync_connection).get_columns("orders")
                    }
                )
                self.assertIn("submission_key", columns)
                self.assertIn("service_name_snapshot", columns)
                self.assertIn("package_name_snapshot", columns)

                indexes = await connection.run_sync(
                    lambda sync_connection: inspect(sync_connection).get_indexes("orders")
                )
                submission_index = next(
                    (index for index in indexes if index["name"] == "ix_orders_submission_key"),
                    None,
                )
                self.assertIsNotNone(submission_index)
                self.assertTrue(submission_index["unique"])

                enum_result = await connection.execute(text(
                    "SELECT e.enumlabel FROM pg_enum e "
                    "JOIN pg_type t ON t.oid = e.enumtypid "
                    "WHERE t.typname = 'order_status'"
                ))
                enum_values = {row[0] for row in enum_result.fetchall()}
                self.assertIn("order_recorded", enum_values)
                self.assertIn("ready_for_admin_handling", enum_values)
                legacy_order_states = await connection.scalar(text(
                    "SELECT COUNT(*) FROM orders WHERE status::text IN "
                    "('awaiting_payment', 'payment_under_review', 'payment_confirmed')"
                ))
                self.assertEqual(legacy_order_states, 0)
        finally:
            await engine.dispose()


    async def test_order_submission_and_invoice_creation_are_idempotent(self):
        engine = create_async_engine(os.environ["DATABASE_URL"])
        try:
            async with AsyncSession(engine, expire_on_commit=False) as session:
                try:
                    suffix = uuid4().hex[:12]
                    user = User(telegram_id=10_000_000_000 + int(suffix, 16) % 1_000_000_000)
                    service = Service(
                        code=f"ci_{suffix}",
                        name="CI Service",
                        is_active=True,
                    )
                    session.add_all([user, service])
                    await session.flush()

                    package = Package(
                        service_id=service.id,
                        code="ci_package",
                        name="CI Package",
                        price_sol=Decimal("2.5"),
                        inclusions="Original inclusions",
                        duration_or_qty="CI quantity",
                        is_active=True,
                    )
                    session.add(package)
                    await session.flush()

                    order_service = OrderService(session)
                    args = {
                        "user": user,
                        "package": package,
                        "project_name": "CI Project",
                        "token_ticker": "CITEST",
                        "pump_fun_url": "https://pump.fun/coin/citest",
                        "contact_username": "ci_test",
                        "extra_data": None,
                        "submission_key": uuid4().hex,
                        "expected_price": Decimal("2.5"),
                    }
                    first, first_created = await order_service.create_order(**args)
                    second, second_created = await order_service.create_order(**args)

                    self.assertTrue(first_created)
                    self.assertFalse(second_created)
                    self.assertEqual(first.id, second.id)
                    self.assertEqual(first.total_sol, Decimal("2.5"))

                    package.price_sol = Decimal("8")
                    package.inclusions = "Changed inclusions"
                    await session.flush()
                    self.assertEqual(first.total_sol, Decimal("2.5"))
                    self.assertEqual(first.package_inclusions_snapshot, "Original inclusions")
                    with self.assertRaisesRegex(ValueError, "price has changed"):
                        await order_service.create_order(
                            **{**args, "submission_key": uuid4().hex}
                        )

                    service.is_active = False
                    await session.flush()
                    with self.assertRaisesRegex(ValueError, "service is no longer available"):
                        await order_service.create_order(
                            **{
                                **args,
                                "submission_key": uuid4().hex,
                                "expected_price": Decimal("8"),
                            }
                        )

                    invoice_service = InvoiceService(session)
                    first_invoice = await invoice_service.create_invoice(first)
                    second_invoice = await invoice_service.create_invoice(first)
                    self.assertEqual(first_invoice.id, second_invoice.id)
                finally:
                    await session.rollback()
        finally:
            await engine.dispose()


if __name__ == "__main__":
    unittest.main()
