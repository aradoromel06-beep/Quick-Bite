"""SQLite data layer for QuickBite (no PyQt code here, so it can be unit tested)."""
import hashlib
import os
from abc import ABC, abstractmethod
import re
import secrets
import sqlite3
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quickbite.db")
PREP_SECONDS = int(os.environ.get("QUICKBITE_PREP_SECONDS", 60))  # demo countdown
MAX_QTY = 10  # maximum quantity of a single item in the cart
CATEGORIES = ["Meals", "Snacks", "Drinks", "Desserts"]
PICKUP_POINTS = ["Main Counter", "Meals Stall Counter", "Drinks & Desserts Counter"]
DT_FMT = "%Y-%m-%d %H:%M:%S"
CATEGORY_PREFIX = {"Meals": "M", "Snacks": "S", "Drinks": "D", "Desserts": "T"}
ONLINE_CHANNELS = ["GCash", "Maya", "PayPal", "Atome Card"]  # choices under Online Payment
WALLETS = ("GCash", "Maya")  # these ask for a mobile number
CHECKOUT_METHODS = ["Online Payment", "Pay at the Counter"]  # shown in the Cart
PAYMENT_METHODS = ONLINE_CHANNELS + ["Pay at the Counter"]  # what is saved with an order
DEFAULT_PAYMENT = "Pay at the Counter"
BEST_SELLERS = ("Chicken Adobo Rice", "Halo-Halo")  # the two items shown as Best Sellers


def food_photo(name):
    """Relative path of the bundled photo for a seed menu item ('' if there is none)."""
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    rel = "assets/food/" + slug + ".jpg"
    return rel if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), rel)) else ""


class ValidationError(Exception):
    """Raised with a user-friendly message when input is invalid."""


class Record(ABC):
    """Abstract base class for one row read from the database (a menu item, an order, ...).

    The row's values are kept in a private dictionary and are read through item access
    (``record["name"]``) or the read-only properties of the subclasses, so the GUI cannot
    change them by accident. Each subclass must say how it describes itself."""

    def __init__(self, data):
        self._data = dict(data)

    def __getitem__(self, key):
        return self._data[key]

    def get(self, key, default=None):
        return self._data.get(key, default)

    def __contains__(self, key):
        return key in self._data

    def to_dict(self):
        return dict(self._data)

    @abstractmethod
    def describe(self):
        """One-line text summary (each subclass writes its own)."""

    def __repr__(self):
        return f"{type(self).__name__}({self.describe()})"


class MenuItem(Record):
    """A dish on the menu. Knows whether it can be ordered and how much of it."""

    @property
    def id(self):
        return self._data["id"]

    @property
    def name(self):
        return self._data["name"]

    @property
    def price(self):
        return self._data["price"]

    @property
    def is_available(self):
        return bool(self._data["available"])

    @property
    def is_best_seller(self):
        return bool(self._data.get("best_seller"))

    @property
    def price_label(self):
        return f"₱{self.price:,.2f}"

    def check_orderable(self, qty):
        """Raise ValidationError if this item cannot be ordered in this quantity."""
        if not self.is_available:
            raise ValidationError(f"Sorry, {self.name} is currently Sold Out!")
        if not 1 <= qty <= MAX_QTY:
            raise ValidationError(f"You can order 1 to {MAX_QTY} of {self.name}.")

    def describe(self):
        state = "Available" if self.is_available else "Sold Out"
        return f"{self._data['code']} | {self.name} | {self.price_label} | {state}"


class Order(Record):
    """An order with its lines. Knows its own life-cycle rules (complete, cancel, refund)."""

    def __init__(self, data, items):
        super().__init__(data)
        self._data["items"] = [dict(line) for line in items]

    @property
    def status(self):
        return self._data["status"]

    @property
    def payment_status(self):
        return self._data["payment_status"]

    @property
    def total_qty(self):
        return sum(line["qty"] for line in self._data["items"])

    def check_completable(self):
        if self.status != "Preparing":
            raise ValidationError(f"Only Preparing orders can be completed (this one is {self.status}).")

    def check_cancellable(self):
        if self.status == "Cancelled":
            raise ValidationError("This order is already cancelled.")
        if self.status == "Completed":
            raise ValidationError("This order is already completed and can no longer be cancelled.")

    def payment_status_after_cancel(self):
        """A paid order is refunded; an unpaid one (Pay at the Counter) is just cancelled."""
        return "Refunded" if self.payment_status == "Paid" else "Cancelled"

    def describe(self):
        return (f"{self._data['ref']} | {self.status} | {self._data['payment_method']} "
                f"({self.payment_status}) | ₱{self._data['total']:,.2f}")


def _now():
    return datetime.now().strftime(DT_FMT)


def parse_dt(text):
    return datetime.strptime(text, DT_FMT)


def validate_wallet_number(number, wallet="GCash"):
    """Accept 09XXXXXXXXX or +639XXXXXXXXX and return the 09XXXXXXXXX form."""
    digits = number.strip().replace(" ", "").replace("-", "")
    if digits.startswith("+63"):
        digits = "0" + digits[3:]
    if not (len(digits) == 11 and digits.isdigit() and digits.startswith("09")):
        raise ValidationError(f"Enter a valid {wallet} number (11 digits, e.g. 09171234567).")
    return digits


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()


# (name, category, description, price, available, popular)
SEED_MENU = [
    ("Chicken Adobo Rice", "Meals", "Soy-vinegar braised chicken over steamed rice.", 65, 1, 1),
    ("Siomai Rice", "Meals", "Steamed pork siomai with garlic rice.", 45, 1, 1),
    ("Pancit Canton", "Meals", "Stir-fried noodles with vegetables.", 45, 1, 1),
    ("Lumpia Rice", "Meals", "Crispy lumpia served with rice.", 50, 0, 1),
    ("Fried Chicken Rice", "Meals", "Crispy fried chicken with rice.", 75, 1, 0),
    ("Longganisa Silog", "Meals", "Sweet longganisa, garlic rice and egg.", 70, 1, 0),
    ("Siomai (4 pcs)", "Snacks", "Four pieces of steamed siomai.", 30, 1, 0),
    ("French Fries", "Snacks", "Golden crispy fries.", 35, 1, 0),
    ("Banana Cue", "Snacks", "Caramelized fried banana on a stick.", 15, 1, 0),
    ("Turon", "Snacks", "Banana and langka in a crispy wrapper.", 20, 0, 0),
    ("Iced Tea", "Drinks", "Chilled sweet tea.", 25, 1, 0),
    ("Lemonade", "Drinks", "Freshly squeezed lemonade.", 30, 1, 0),
    ("Bottled Water", "Drinks", "500 ml purified water.", 15, 1, 0),
    ("Iced Coffee", "Drinks", "Cold brew with milk.", 40, 0, 0),
    ("Halo-Halo", "Desserts", "Shaved ice with sweet beans, fruits and leche flan.", 45, 1, 0),
    ("Leche Flan", "Desserts", "Creamy caramel custard.", 35, 1, 0),
    ("Buko Pandan", "Desserts", "Coconut and pandan jelly dessert.", 30, 0, 0),
    ("Ice Cream Cup", "Desserts", "Single scoop ice cream cup.", 25, 1, 0),
]


class Database:
    def __init__(self, path=DB_PATH, prep_seconds=PREP_SECONDS):
        self.prep_seconds = prep_seconds
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        try:
            self.conn.execute("PRAGMA foreign_keys = ON")
            self._create_tables()
            self._seed()
        except sqlite3.Error:
            self.conn.close()  # do not keep a damaged file locked
            raise

    # ---------- setup ----------
    def _create_tables(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            pickup TEXT NOT NULL DEFAULT 'Main Counter',
            notifications INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            price REAL NOT NULL,
            available INTEGER NOT NULL DEFAULT 1,
            popular INTEGER NOT NULL DEFAULT 0,
            image_path TEXT NOT NULL DEFAULT '',
            best_seller INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ref TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL REFERENCES users(id),
            total REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Preparing',
            placed_at TEXT NOT NULL,
            ready_at TEXT NOT NULL,
            pickup TEXT NOT NULL,
            notified INTEGER NOT NULL DEFAULT 0,
            payment_method TEXT NOT NULL DEFAULT 'Pay at the Counter',
            payment_status TEXT NOT NULL DEFAULT 'Unpaid'
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            qty INTEGER NOT NULL,
            price REAL NOT NULL
        );
        """)
        # Upgrade a database file created by an older version of the program.
        for table, column, definition in (
                ("menu_items", "best_seller", "INTEGER NOT NULL DEFAULT 0"),
                ("orders", "payment_method", "TEXT NOT NULL DEFAULT 'Pay at the Counter'"),
                ("orders", "payment_status", "TEXT NOT NULL DEFAULT 'Unpaid'")):
            have = [row["name"] for row in self.conn.execute(f"PRAGMA table_info({table})")]
            if column not in have:
                self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        self.conn.commit()

    def _seed(self):
        if self.conn.execute("SELECT COUNT(*) FROM menu_items").fetchone()[0] == 0:
            for name, cat, desc, price, avail, popular in SEED_MENU:
                self._insert_item(name, cat, desc, price, avail, popular, food_photo(name))
        if self.conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            self._insert_user("2026-12345", "Romel Arado", "romel.arado.345@umindanao.edu.ph",
                              "student123", "student")
            self._insert_user("admin", "Canteen Staff", "staff@umindanao.edu.ph",
                              "admin123", "admin")
            student = self.conn.execute(
                "SELECT id FROM users WHERE student_id='2026-12345'").fetchone()["id"]
            self._seed_orders(student)
        self.conn.execute("UPDATE orders SET payment_method='Pay at the Counter' "
                          "WHERE payment_method='Cash on Delivery'")  # old database files
        for (name,) in self.conn.execute("SELECT name FROM menu_items WHERE image_path=''").fetchall():
            if food_photo(name):  # older database files: add the bundled photo
                self.conn.execute("UPDATE menu_items SET image_path=? WHERE name=?", (food_photo(name), name))
        if not self.conn.execute("SELECT 1 FROM menu_items WHERE best_seller=1").fetchone():
            self.conn.executemany("UPDATE menu_items SET best_seller=1 WHERE name=?",
                                  [(name,) for name in BEST_SELLERS])
        self.conn.commit()

    def _seed_orders(self, user_id):
        now = datetime.now()
        yesterday = now - timedelta(days=1)
        self._insert_order(user_id, [("Siomai Rice", 2, 45)], yesterday,
                           yesterday + timedelta(minutes=10), "Completed", 1)
        just_now = now - timedelta(seconds=self.prep_seconds // 4)
        self._insert_order(user_id, [("Chicken Adobo Rice", 1, 65)], just_now,
                           just_now + timedelta(seconds=self.prep_seconds), "Preparing", 0)

    def _insert_order(self, user_id, lines, placed, ready, status, notified, pickup="Main Counter",
                      payment_method=DEFAULT_PAYMENT):
        total = sum(q * p for _, q, p in lines)
        # Online payments are treated as paid when the order is placed (simulated:
        # there is no real payment gateway). Pay at the Counter is paid when the customer pays at the counter.
        payment_status = "Unpaid" if payment_method == "Pay at the Counter" else "Paid"
        if status == "Completed" and payment_method == "Pay at the Counter":
            payment_status = "Paid"
        cur = self.conn.execute(
            "INSERT INTO orders (ref, user_id, total, status, placed_at, ready_at, pickup, notified,"
            " payment_method, payment_status) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (secrets.token_hex(6), user_id, total, status, placed.strftime(DT_FMT),
             ready.strftime(DT_FMT), pickup, notified, payment_method, payment_status))
        order_id = cur.lastrowid
        self.conn.execute("UPDATE orders SET ref=? WHERE id=?",
                          (f"QB-{122 + order_id:05d}", order_id))
        self.conn.executemany(
            "INSERT INTO order_items (order_id, name, qty, price) VALUES (?,?,?,?)",
            [(order_id, n, q, p) for n, q, p in lines])
        return order_id

    # ---------- users ----------
    def _insert_user(self, student_id, name, email, password, role="student"):
        salt = secrets.token_hex(8)
        self.conn.execute(
            "INSERT INTO users (student_id, name, email, salt, password_hash, role)"
            " VALUES (?,?,?,?,?,?)",
            (student_id, name, email, salt, hash_password(password, salt), role))

    def authenticate(self, student_id, password):
        """Return the user row as a dict, or None if the login is wrong."""
        row = self.conn.execute("SELECT * FROM users WHERE student_id=?",
                                (student_id.strip(),)).fetchone()
        if row and hash_password(password, row["salt"]) == row["password_hash"]:
            return dict(row)
        return None

    def register_student(self, student_id, name, email, password):
        student_id, name, email = student_id.strip(), name.strip(), email.strip()
        if not student_id:
            raise ValidationError("Student ID is required.")
        if not name:
            raise ValidationError("Name is required.")
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValidationError("Please enter a valid email address.")
        if len(password) < 6:
            raise ValidationError("Password must be at least 6 characters.")
        if self.conn.execute("SELECT 1 FROM users WHERE student_id=?", (student_id,)).fetchone():
            raise ValidationError("That Student ID is already registered.")
        self._insert_user(student_id, name, email, password)
        self.conn.commit()

    def reset_password(self, student_id, email, new_password):
        """Forgot password: allowed for student accounts when the e-mail matches the one on file.
        The error message is the same for an unknown ID and a wrong e-mail, so it does not reveal
        which student IDs exist. (Prototype: no e-mail is sent.)"""
        row = self.conn.execute("SELECT id, email, role FROM users WHERE student_id=?",
                                (student_id.strip(),)).fetchone()
        if (row is None or row["role"] != "student"
                or row["email"].strip().lower() != email.strip().lower()):
            raise ValidationError("Student ID and e-mail do not match our records.")
        if len(new_password) < 6:
            raise ValidationError("Password must be at least 6 characters.")
        salt = secrets.token_hex(8)
        self.conn.execute("UPDATE users SET salt=?, password_hash=? WHERE id=?",
                          (salt, hash_password(new_password, salt), row["id"]))
        self.conn.commit()

    def get_user(self, user_id):
        return dict(self.conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone())

    def update_name(self, user_id, name):
        name = name.strip()
        if not name:
            raise ValidationError("Name cannot be empty.")
        self.conn.execute("UPDATE users SET name=? WHERE id=?", (name, user_id))
        self.conn.commit()

    def set_pickup(self, user_id, pickup):
        if pickup not in PICKUP_POINTS:
            raise ValidationError("Unknown pickup point.")
        self.conn.execute("UPDATE users SET pickup=? WHERE id=?", (pickup, user_id))
        self.conn.commit()

    def set_notifications(self, user_id, enabled):
        self.conn.execute("UPDATE users SET notifications=? WHERE id=?", (int(enabled), user_id))
        self.conn.commit()

    # ---------- menu ----------
    def _insert_item(self, name, category, description, price, available, popular, image_path):
        prefix = CATEGORY_PREFIX.get(category, "X")
        count = self.conn.execute("SELECT COUNT(*) FROM menu_items WHERE category=?",
                                  (category,)).fetchone()[0]
        code = f"{prefix}{count + 1}"
        while self.conn.execute("SELECT 1 FROM menu_items WHERE code=?", (code,)).fetchone():
            count += 1
            code = f"{prefix}{count + 1}"
        cur = self.conn.execute(
            "INSERT INTO menu_items (code, name, category, description, price, available,"
            " popular, image_path) VALUES (?,?,?,?,?,?,?,?)",
            (code, name, category, description, price, int(available), int(popular), image_path))
        return cur.lastrowid

    @staticmethod
    def _check_item(name, category, price):
        name = name.strip()
        if not name:
            raise ValidationError("Item name is required.")
        if category not in CATEGORIES:
            raise ValidationError("Please choose a valid category.")
        try:
            price = float(price)
        except (TypeError, ValueError):
            raise ValidationError("Price must be a number.")
        if price <= 0:
            raise ValidationError("Price must be greater than zero.")
        return name, round(price, 2)

    def add_item(self, name, category, description, price, available=True, image_path=""):
        name, price = self._check_item(name, category, price)
        item_id = self._insert_item(name, category, description.strip(), price,
                                    available, False, image_path)
        self.conn.commit()
        return item_id

    def update_item(self, item_id, name, category, description, price, available, image_path):
        name, price = self._check_item(name, category, price)
        self.conn.execute(
            "UPDATE menu_items SET name=?, category=?, description=?, price=?, available=?,"
            " image_path=? WHERE id=?",
            (name, category, description.strip(), price, int(available), image_path, item_id))
        self.conn.commit()

    def set_item_available(self, item_id, available):
        self.conn.execute("UPDATE menu_items SET available=? WHERE id=?", (int(available), item_id))
        self.conn.commit()

    def get_item(self, item_id):
        row = self.conn.execute("SELECT * FROM menu_items WHERE id=?", (item_id,)).fetchone()
        return MenuItem(row) if row else None

    def list_items(self, category=None, keyword="", availability=None, popular_only=False,
                   best_seller_only=False):
        """availability: None = all, True = available only, False = sold out only."""
        sql, args = "SELECT * FROM menu_items WHERE 1=1", []
        if category and category != "All":
            sql += " AND category=?"
            args.append(category)
        if availability is not None:
            sql += " AND available=?"
            args.append(int(availability))
        if popular_only:
            sql += " AND popular=1"
        if best_seller_only:
            sql += " AND best_seller=1"
        sql += " ORDER BY category, id"
        rows = self.conn.execute(sql, args).fetchall()
        if keyword.strip():
            # match only at the start of a word, so "tea" does not find "steamed"
            pattern = re.compile(r"(?<!\w)" + re.escape(keyword.strip()), re.IGNORECASE)
            rows = [r for r in rows
                    if any(pattern.search(r[f] or "") for f in ("name", "category", "description", "code"))]
        return [MenuItem(r) for r in rows]

    # ---------- orders ----------
    def place_order(self, user_id, cart, payment_method=DEFAULT_PAYMENT):
        """cart: {item_id: qty}. Returns the new order dict."""
        if not cart:
            raise ValidationError("Your cart is empty. Add something first!")
        if payment_method not in PAYMENT_METHODS:
            raise ValidationError("Please choose a valid payment method.")
        lines = []
        for item_id, qty in cart.items():
            item = self.get_item(item_id)
            if item is None:
                raise ValidationError("An item in your cart no longer exists.")
            item.check_orderable(qty)
            lines.append((item["name"], qty, item["price"]))
        user = self.get_user(user_id)
        now = datetime.now()
        order_id = self._insert_order(user_id, lines, now,
                                      now + timedelta(seconds=self.prep_seconds),
                                      "Preparing", 0, user["pickup"], payment_method)
        self.conn.commit()
        return self.get_order(order_id)

    def refresh_statuses(self):
        self.conn.execute("UPDATE orders SET status='Completed', payment_status='Paid'"
                          " WHERE status='Preparing' AND ready_at<=?", (_now(),))
        self.conn.commit()

    def mark_order_completed(self, order_id):
        order = self.get_order(order_id)
        if order is None:
            raise ValidationError("Order not found.")
        order.check_completable()
        self.conn.execute("UPDATE orders SET status='Completed', payment_status='Paid', ready_at=?"
                          " WHERE id=?", (_now(), order_id))
        self.conn.commit()

    def cancel_order(self, order_id, user_id):
        """Let a customer cancel their own order while it is still Preparing."""
        self.refresh_statuses()
        order = self.get_order(order_id)
        if order is None or order["user_id"] != user_id:
            raise ValidationError("Order not found.")
        order.check_cancellable()
        refund = order.payment_status_after_cancel()
        self.conn.execute("UPDATE orders SET status='Cancelled', payment_status=?, notified=1"
                          " WHERE id=?", (refund, order_id))
        self.conn.commit()
        return self.get_order(order_id)

    def get_order(self, order_id):
        row = self.conn.execute(
            "SELECT o.*, u.name AS customer, u.student_id AS student_no FROM orders o"
            " JOIN users u ON u.id=o.user_id WHERE o.id=?", (order_id,)).fetchone()
        if row is None:
            return None
        lines = self.conn.execute("SELECT name, qty, price FROM order_items WHERE order_id=?", (order_id,))
        return Order(row, lines)

    def list_orders(self, user_id=None, status=None):
        """Newest first. user_id=None lists every order (staff view)."""
        self.refresh_statuses()
        sql, args = "SELECT id FROM orders WHERE 1=1", []
        if user_id is not None:
            sql += " AND user_id=?"
            args.append(user_id)
        if status and status != "All":
            sql += " AND status=?"
            args.append(status)
        sql += " ORDER BY placed_at DESC, id DESC"
        return [self.get_order(r["id"]) for r in self.conn.execute(sql, args).fetchall()]

    def pop_ready_notifications(self, user_id):
        """Return orders that just became Completed and mark them as notified."""
        self.refresh_statuses()
        rows = self.conn.execute(
            "SELECT id FROM orders WHERE user_id=? AND status='Completed' AND notified=0",
            (user_id,)).fetchall()
        orders = [self.get_order(r["id"]) for r in rows]
        self.conn.execute("UPDATE orders SET notified=1 WHERE user_id=? AND status='Completed'",
                          (user_id,))
        self.conn.commit()
        return orders

    # ---------- dashboard (data for the staff Dashboard tab) ----------
    def dashboard_stats(self, top_n=5, days=7):
        """Numbers for the staff dashboard. Cancelled orders do not count as sales."""
        self.refresh_statuses()
        scalar = lambda sql, args=(): self.conn.execute(sql, args).fetchone()[0]
        today = datetime.now().strftime("%Y-%m-%d")
        stats = {
            "orders_by_status": {s: scalar("SELECT COUNT(*) FROM orders WHERE status=?", (s,))
                                 for s in ("Preparing", "Completed", "Cancelled")},
            "total_sales": scalar("SELECT COALESCE(SUM(total),0) FROM orders WHERE status!='Cancelled'"),
            "sales_today": scalar("SELECT COALESCE(SUM(total),0) FROM orders"
                                  " WHERE status!='Cancelled' AND substr(placed_at,1,10)=?", (today,)),
            "items_available": scalar("SELECT COUNT(*) FROM menu_items WHERE available=1"),
            "items_sold_out": scalar("SELECT COUNT(*) FROM menu_items WHERE available=0"),
            "customers": scalar("SELECT COUNT(*) FROM users WHERE role='student'"),
        }
        stats["top_items"] = [
            (r["name"], r["qty"]) for r in self.conn.execute(
                "SELECT oi.name AS name, SUM(oi.qty) AS qty FROM order_items oi"
                " JOIN orders o ON o.id=oi.order_id WHERE o.status!='Cancelled'"
                " GROUP BY oi.name ORDER BY qty DESC, oi.name LIMIT ?", (top_n,))]
        stats["sales_by_payment"] = {
            method: scalar("SELECT COALESCE(SUM(total),0) FROM orders"
                           " WHERE status!='Cancelled' AND payment_method=?", (method,))
            for method in PAYMENT_METHODS}
        older = scalar("SELECT COALESCE(SUM(total),0) FROM orders"
                       " WHERE status!='Cancelled' AND payment_method='Online Payment'")
        if older:  # orders saved before the online channels were listed one by one
            stats["sales_by_payment"]["Online Payment"] = older
        first_day = (datetime.now() - timedelta(days=days - 1)).strftime("%Y-%m-%d")
        daily = {r["day"]: r["total"] for r in self.conn.execute(
            "SELECT substr(placed_at,1,10) AS day, SUM(total) AS total FROM orders"
            " WHERE status!='Cancelled' AND substr(placed_at,1,10)>=? GROUP BY day", (first_day,))}
        stats["daily_sales"] = [
            ((datetime.now() - timedelta(days=days - 1 - i)).strftime("%Y-%m-%d"),
             daily.get((datetime.now() - timedelta(days=days - 1 - i)).strftime("%Y-%m-%d"), 0))
            for i in range(days)]
        return stats
