import unittest
from datetime import datetime, timedelta

from services.auth_service import create_user_record, verify_user_credentials
from services.fare_service import calculate_refund_amount, calculate_total_fare
from services.seat_lock_service import lock_seat, release_expired_locks


class TestBookingSystem(unittest.TestCase):
    def test_user_declared_credentials(self):
        user = create_user_record("ravi_travel", "Ravi", "ravi@example.com", "9876543210", "SecurePass123")
        self.assertEqual(user["username"], "ravi_travel")
        self.assertTrue(verify_user_credentials(user["password_hash"], "SecurePass123"))
        self.assertFalse(verify_user_credentials(user["password_hash"], "WrongPass"))

    def test_worked_fare_calculation(self):
        fare = calculate_total_fare(base_fare=4500, passengers=2, taxes_and_fees=800, discount=300)
        self.assertEqual(fare["total_fare"], 9500)

    def test_seat_lock_and_expiry(self):
        now = datetime(2026, 12, 10, 10, 0, 0)
        seat = {"seat_no": "A1", "status": "AVAILABLE", "locked_by_user_id": None, "locked_until": None}
        self.assertTrue(lock_seat(seat, user_id=1, lock_minutes=10, now=now))
        self.assertFalse(lock_seat(seat, user_id=2, lock_minutes=10, now=now + timedelta(minutes=2)))

        release_expired_locks([seat], now=now + timedelta(minutes=11))
        self.assertEqual(seat["status"], "AVAILABLE")

    def test_refund_tiers(self):
        dep = datetime(2026, 12, 15, 12, 0, 0)
        r90 = calculate_refund_amount(1000, dep, now=dep - timedelta(hours=50))
        r75 = calculate_refund_amount(1000, dep, now=dep - timedelta(hours=30))
        r50 = calculate_refund_amount(1000, dep, now=dep - timedelta(hours=12))
        r0 = calculate_refund_amount(1000, dep, now=dep - timedelta(hours=2))
        self.assertEqual(r90["refund_amount"], 900)
        self.assertEqual(r75["refund_amount"], 750)
        self.assertEqual(r50["refund_amount"], 500)
        self.assertEqual(r0["refund_amount"], 0)


if __name__ == "__main__":
    unittest.main()
