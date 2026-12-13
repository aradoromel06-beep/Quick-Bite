"""Unit tests for the QuickBite data layer. Run:  python -m unittest -v"""
import unittest

from database import (Database, MenuItem, Order, Record, ValidationError, MAX_QTY,
                      validate_gcash_number)


class QuickBiteTests(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:", prep_seconds=60)
        self.student = self.db.authenticate("2026-12345", "student123")

    # --- login ---
    def test_login_normal(self):
        self.assertIsNotNone(self.student)

    def test_login_wrong_password(self):
        self.assertIsNone(self.db.authenticate("2026-12345", "wrong"))

    # --- menu management (SRV_001 / SRV_NEG_001) ---
    def test_add_item_normal(self):
        item_id = self.db.add_item("Spaghetti", "Meals", "Sweet pasta", "55")
        self.assertEqual(self.db.get_item(item_id)["name"], "Spaghetti")

    def test_add_item_without_name(self):
        with self.assertRaises(ValidationError) as ctx:
            self.db.add_item("   ", "Meals", "", "55")
        self.assertEqual(str(ctx.exception), "Item name is required.")

    def test_add_item_bad_price(self):
        for bad in ("abc", "0", "-5", ""):
            with self.assertRaises(ValidationError):
                self.db.add_item("X", "Meals", "", bad)

    # --- search / filter (SRV_003, SRV_NEG_002, SRV_004) ---
    def test_search_found_and_not_found(self):
        self.assertTrue(self.db.list_items(keyword="rice"))
        self.assertEqual(self.db.list_items(keyword="zzzz"), [])
        # "tea" must not match the "tea" inside "steamed"
        self.assertEqual([i["name"] for i in self.db.list_items(keyword="TEA")], ["Iced Tea"])

    def test_filter_category_and_availability(self):
        drinks = self.db.list_items(category="Drinks")
        self.assertTrue(all(i["category"] == "Drinks" for i in drinks))
        sold_out = self.db.list_items(availability=False)
        self.assertEqual(len(sold_out), 4)  # M4, S4, D4, T3

    # --- activate / deactivate (SRV_006) ---
    def test_toggle_availability(self):
        item = self.db.list_items(keyword="Lumpia")[0]
        self.db.set_item_available(item["id"], True)
        self.assertTrue(self.db.get_item(item["id"])["available"])

    # --- cart / ordering ---
    def test_place_order_normal(self):
        item = self.db.list_items(keyword="Iced Tea")[0]
        order = self.db.place_order(self.student["id"], {item["id"]: 2})
        self.assertEqual(order["total"], 50)
        self.assertEqual(order["status"], "Preparing")
        self.assertTrue(order["ref"].startswith("QB-"))

    def test_quantity_boundary(self):
        item = self.db.list_items(keyword="Iced Tea")[0]
        self.db.place_order(self.student["id"], {item["id"]: MAX_QTY})  # boundary OK
        with self.assertRaises(ValidationError):
            self.db.place_order(self.student["id"], {item["id"]: MAX_QTY + 1})

    def test_sold_out_item_rejected(self):
        item = self.db.list_items(keyword="Lumpia")[0]
        with self.assertRaises(ValidationError):
            self.db.place_order(self.student["id"], {item["id"]: 1})

    def test_empty_cart_rejected(self):
        with self.assertRaises(ValidationError):
            self.db.place_order(self.student["id"], {})

    def test_order_becomes_completed_and_notifies_once(self):
        db = Database(":memory:", prep_seconds=0)
        user = db.authenticate("2026-12345", "student123")
        item = db.list_items(keyword="Iced Tea")[0]
        db.place_order(user["id"], {item["id"]: 1})
        self.assertGreaterEqual(len(db.pop_ready_notifications(user["id"])), 1)
        self.assertEqual(db.pop_ready_notifications(user["id"]), [])

    # --- cancel order ---
    def _tea_order(self, db=None, user=None, payment="Pay at the Counter"):
        db, user = db or self.db, user or self.student
        tea = db.list_items(keyword="Iced Tea")[0]["id"]
        return db.place_order(user["id"], {tea: 1}, payment)

    def test_cancel_preparing_order(self):
        order = self._tea_order()
        cancelled = self.db.cancel_order(order["id"], self.student["id"])
        self.assertEqual(cancelled["status"], "Cancelled")
        self.assertEqual(cancelled["payment_status"], "Cancelled")  # nothing was paid (pay at the counter)

    def test_cancel_paid_order_is_refunded(self):
        order = self._tea_order(payment="GCash")
        self.assertEqual(order["payment_status"], "Paid")
        self.assertEqual(self.db.cancel_order(order["id"], self.student["id"])["payment_status"],
                         "Refunded")

    def test_cannot_cancel_twice_or_after_completed(self):
        order = self._tea_order()
        self.db.cancel_order(order["id"], self.student["id"])
        with self.assertRaises(ValidationError):
            self.db.cancel_order(order["id"], self.student["id"])
        fast = Database(":memory:", prep_seconds=0)  # orders complete immediately
        user = fast.authenticate("2026-12345", "student123")
        done = self._tea_order(fast, user)
        with self.assertRaises(ValidationError) as ctx:
            fast.cancel_order(done["id"], user["id"])
        self.assertIn("already completed", str(ctx.exception))

    def test_cannot_cancel_someone_elses_order(self):
        order = self._tea_order()
        self.db.register_student("2026-9", "Ann", "ann@umindanao.edu.ph", "secret1")
        ann = self.db.authenticate("2026-9", "secret1")
        with self.assertRaises(ValidationError):
            self.db.cancel_order(order["id"], ann["id"])

    def test_cancelled_order_never_completes_or_notifies(self):
        fast = Database(":memory:", prep_seconds=1)
        user = fast.authenticate("2026-12345", "student123")
        order = self._tea_order(fast, user)
        fast.cancel_order(order["id"], user["id"])
        fast.conn.execute("UPDATE orders SET ready_at='2000-01-01 00:00:00'")  # time has passed
        fast.refresh_statuses()
        self.assertEqual(fast.get_order(order["id"])["status"], "Cancelled")
        with self.assertRaises(ValidationError):
            fast.mark_order_completed(order["id"])

    # --- best sellers ---
    def test_two_best_sellers(self):
        names = sorted(i["name"] for i in self.db.list_items(best_seller_only=True))
        self.assertEqual(names, ["Chicken Adobo Rice", "Halo-Halo"])

    # --- payment methods ---
    def test_payment_methods(self):
        self.assertEqual(self._tea_order(payment="Online Payment")["payment_method"], "Online Payment")
        self.assertEqual(self._tea_order(payment="GCash")["payment_status"], "Paid")
        counter = self._tea_order(payment="Pay at the Counter")
        self.assertEqual(counter["payment_status"], "Unpaid")
        with self.assertRaises(ValidationError):
            self._tea_order(payment="Bitcoin")

    def test_gcash_number_validation(self):
        self.assertEqual(validate_gcash_number("0917 123 4567"), "09171234567")  # normal
        self.assertEqual(validate_gcash_number("+639171234567"), "09171234567")
        self.assertEqual(validate_gcash_number("09171234567"), "09171234567")    # boundary: 11 digits
        for bad in ("", "0917123456", "091712345678", "08171234567", "09abc234567"):
            with self.assertRaises(ValidationError):
                validate_gcash_number(bad)

    # --- dashboard data ---
    def test_dashboard_stats_ignore_cancelled(self):
        before = self.db.dashboard_stats()
        order = self._tea_order(payment="GCash")
        after = self.db.dashboard_stats()
        self.assertEqual(after["total_sales"], before["total_sales"] + 25)
        self.assertEqual(after["sales_by_payment"]["GCash"], 25)
        self.db.cancel_order(order["id"], self.student["id"])
        final = self.db.dashboard_stats()
        self.assertEqual(final["total_sales"], before["total_sales"])
        self.assertEqual(final["orders_by_status"]["Cancelled"], 1)
        self.assertEqual(len(final["daily_sales"]), 7)
        self.assertTrue(final["top_items"])

    # --- forgot password ---
    def test_reset_password_normal(self):
        self.db.reset_password("2026-12345", "  ROMEL.ARADO.345@umindanao.edu.ph ", "newpass1")
        self.assertIsNone(self.db.authenticate("2026-12345", "student123"))  # old one stops working
        self.assertIsNotNone(self.db.authenticate("2026-12345", "newpass1"))

    def test_reset_password_invalid(self):
        for sid, email, pw in (("2026-12345", "wrong@umindanao.edu.ph", "newpass1"),  # wrong e-mail
                               ("nobody", "romel.arado.345@umindanao.edu.ph", "newpass1"),  # no such ID
                               ("admin", "staff@umindanao.edu.ph", "newpass1"),  # staff not allowed
                               ("2026-12345", "romel.arado.345@umindanao.edu.ph", "12345")):  # too short
            with self.assertRaises(ValidationError):
                self.db.reset_password(sid, email, pw)
        self.assertIsNotNone(self.db.authenticate("2026-12345", "student123"))  # nothing changed
        self.db.reset_password("2026-12345", "romel.arado.345@umindanao.edu.ph", "123456")  # boundary: 6

    # --- registration ---
    def test_register_validation(self):
        with self.assertRaises(ValidationError):
            self.db.register_student("2026-12345", "Dup", "a@b.com", "secret1")
        with self.assertRaises(ValidationError):
            self.db.register_student("2026-9", "Ann", "not-an-email", "secret1")
        self.db.register_student("2026-9", "Ann", "ann@umindanao.edu.ph", "secret1")
        self.assertIsNotNone(self.db.authenticate("2026-9", "secret1"))

    # --- MenuItem / Order classes ---
    def test_menu_item_class(self):
        item = self.db.list_items(keyword="Iced Tea")[0]
        self.assertIsInstance(item, MenuItem)
        self.assertIsInstance(item, Record)  # inheritance
        self.assertEqual((item.name, item["name"], item.price_label), ("Iced Tea", "Iced Tea", "₱25.00"))
        self.assertTrue(item.is_available)
        item.check_orderable(MAX_QTY)  # boundary OK
        with self.assertRaises(ValidationError):
            item.check_orderable(MAX_QTY + 1)
        with self.assertRaises(AttributeError):  # read-only property (encapsulation)
            item.price = 1
        sold_out = self.db.list_items(keyword="Lumpia")[0]
        self.assertFalse(sold_out.is_available)
        with self.assertRaises(ValidationError):
            sold_out.check_orderable(1)

    def test_order_class(self):
        tea = self.db.list_items(keyword="Iced Tea")[0]["id"]
        order = self.db.place_order(self.student["id"], {tea: 3}, "GCash")
        self.assertIsInstance(order, Order)
        self.assertEqual((order.status, order.payment_status, order.total_qty), ("Preparing", "Paid", 3))
        self.assertEqual(order.payment_status_after_cancel(), "Refunded")
        order.check_cancellable()  # no error while Preparing
        counter = self.db.place_order(self.student["id"], {tea: 1}, "Pay at the Counter")
        self.assertEqual(counter.payment_status_after_cancel(), "Cancelled")
        done = self.db.get_order(order["id"])
        self.db.mark_order_completed(done["id"])
        with self.assertRaises(ValidationError):
            self.db.get_order(done["id"]).check_cancellable()

    def test_polymorphic_describe_and_abstract_base(self):
        tea = self.db.list_items(keyword="Iced Tea")[0]
        order = self.db.place_order(self.student["id"], {tea["id"]: 1})
        self.assertIn("Iced Tea", tea.describe())      # same method name,
        self.assertIn(order["ref"], order.describe())  # different result per class
        with self.assertRaises(TypeError):             # Record cannot be created directly
            Record({})


if __name__ == "__main__":
    unittest.main()
