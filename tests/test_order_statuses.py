import unittest

from bot.db.models import OrderStatus, PaymentStatus
from bot.keyboards.admin import ADMIN_ORDER_STATUSES


class OrderLifecycleTests(unittest.TestCase):
    def test_admin_order_statuses_are_fulfilment_only(self):
        self.assertEqual(
            ADMIN_ORDER_STATUSES,
            (
                OrderStatus.ORDER_RECORDED,
                OrderStatus.AWAITING_CONFIRMATION,
                OrderStatus.READY_FOR_ADMIN_HANDLING,
                OrderStatus.IN_PROGRESS,
                OrderStatus.COMPLETED,
                OrderStatus.CANCELLED,
            ),
        )
        self.assertTrue(set(ADMIN_ORDER_STATUSES).isdisjoint(set(PaymentStatus)))

    def test_payment_statuses_remain_independent(self):
        self.assertEqual(
            set(PaymentStatus),
            {
                PaymentStatus.AWAITING_PAYMENT,
                PaymentStatus.PAYMENT_UNDER_REVIEW,
                PaymentStatus.PAYMENT_CONFIRMED,
            },
        )


if __name__ == "__main__":
    unittest.main()
