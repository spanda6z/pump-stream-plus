"""PostgreSQL schema smoke tests (enabled in CI after Alembic upgrade)."""

import os
import unittest

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import create_async_engine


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
        finally:
            await engine.dispose()


if __name__ == "__main__":
    unittest.main()
