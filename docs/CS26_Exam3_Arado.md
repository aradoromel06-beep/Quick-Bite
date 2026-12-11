# QuickBite – UM Campus Canteen Ordering System
## Technical Documentation – CS 26 Exam 3 (Weeks 6–7)

## 1. Project Information

| Field | Details |
|---|---|
| Project title | QuickBite – UM Campus Canteen Ordering System |
| Student | Romel Arado (Student ID 2026-12345) |
| Course / section | CS 26 – Software Development Fundamentals  |
| Examination | Exam 3 – Technical Documentation |
| Development tools | PyCharm 2026.3.1, Python 3.11.18, SQLite 3.53.1 (`sqlite3` module), PyQt6 6.12.1 (Qt 6.12.0) |
| Operating system | Windows 11 Pro (10.0.26200) |
| Project folder | `quickbite/` (entry point: `main.py`) |
| Submission date | December 9, 2026 |

This document is the Markdown report required for Exam 3. It is based on the QuickBite prototype from the earlier examinations, in the form it has now (dark theme, food photos, "Pay at the Counter" payment). Everything described below exists in the code. Things that do **not** exist are listed in Section 9 as limitations.

---

## 2. System Overview and Objectives

### 2.1 Problem Description

At the University of Mindanao canteen, students line up to order and pay, and they cannot tell whether an item is sold out until they reach the counter. Long lines at lunch waste break time, and staff have no simple record of what was ordered or sold. QuickBite is a desktop application that lets a student browse the menu with photos, build a cart, choose a payment method, and place an order ahead of time. Canteen staff manage the menu, process orders, and see a sales dashboard in the same program.

### 2.2 Intended Users

- **Student (customer):** Registers or logs in, browses and searches the menu, adds items to a cart, places and cancels orders, and receives a notification when an order is ready.
- **Canteen staff (admin):** Adds, edits, activates or deactivates menu items, marks orders as completed, and reviews the dashboard.

### 2.3 Objectives

1. Let students order from a photo menu and avoid sold-out items before they queue.
2. Store users, menu items and orders **persistently** in one SQLite file (`quickbite.db`).
3. Reject invalid input (empty cart, quantity above 10, sold-out items, bad prices, bad GCash number, wrong password) with understandable messages.
4. Support three payment methods: **Online Payment, GCash, Pay at the Counter** (simulated; no real payment gateway).
5. Give staff tools to manage the menu and orders, and a dashboard of sales figures.
6. Verify the key workflows with automated unit tests (28 tests) and a written test matrix.

### 2.4 Key Features: Completed vs. Planned

| Feature | Status |
|---|---|
| Student login, registration, show/hide password, forgot password | Completed |
| Menu with photos, categories, search, Best Seller tags, sold-out handling | Completed |
| Cart (add, +/−, remove, clear, max 10 per item) | Completed |
| Checkout with Online Payment / GCash / Pay at the Counter (simulated) | Completed |
| Order tracking with countdown, "ready" notification, cancel order | Completed |
| Staff: menu management (add/edit/view/activate), order management, dashboard | Completed |
| Account page (name, default pickup point, notification switch) | Completed |
| Real payment gateway, real e-mail for password reset | **Planned, not implemented** |
| Screen to create staff accounts / manage roles | **Planned, not implemented** |

## 3. Functional Requirements and Workflow

### 3.1 Functional Requirements

| ID | Requirement | Implemented by |
|---|---|---|
| FR-01 | A student can register an account | `Database.register_student()`, `RegisterDialog` |
| FR-02 | Users log in with ID and password | `Database.authenticate()`, `LoginPage.login()` |
| FR-03 | View, search and filter menu items | `Database.list_items()`, `MenuPage`, `ItemGrid` |
| FR-04 | Maintain a cart with quantity limits | `StudentShell.add_to_cart()`, `change_qty()` |
| FR-05 | Place an order with a payment method | `Database.place_order()`, `CartPage.place_order()`, `PaymentDialog` |
| FR-06 | Cancel an order that is still Preparing | `Database.cancel_order()`, `OrdersPage.cancel_order()` |
| FR-07 | Notify the student when the order is ready | `Database.pop_ready_notifications()`, `StudentShell.check_notifications()` |
| FR-08 | Staff add / edit / activate / deactivate items | `Database.add_item()`, `update_item()`, `set_item_available()`, `ItemDialog` |
| FR-09 | Staff mark orders completed | `Database.mark_order_completed()`, `OrderManagement.complete()` |
| FR-10 | Staff dashboard of sales | `Database.dashboard_stats()`, `DashboardPage` |
| FR-11 | Show errors in plain language | `ValidationError` caught in every dialog / page |

### 3.2 Input–Process–Output

| Input | Process | Output |
|---|---|---|
| Student ID + password | Hash the password with the stored salt and compare | Student home or staff shell; or "Incorrect Student ID or password." |
| Cart (item id → quantity) + payment method | Validate availability, quantity (1–10), method; insert order and its lines | Order number `QB-xxxxx`, status Preparing, payment status Paid/Unpaid |
| Item name, category, description, price, status, image | Validate; insert or update `menu_items` | Updated menu list for students and staff |
| Search text / category / status | Parameterized `SELECT … LIKE ?` | Matching item cards |
| Order id (staff "Mark as Completed" or timer) | Update status to Completed and payment status to Paid | Student gets a "ready" toast once |

---

### 3.3 Workflow Overview

```text
Student:  register / log in → browse or search menu → add to cart → choose payment
          → confirm → order saved (Preparing) → [cancel]  or  wait → "ready" toast (Completed)
Staff:    log in → dashboard / menu management (add, edit, activate) / orders → Mark as Completed
```

A complete step-by-step transaction (placing and cancelling an order) is in Section 7.1.

---

## 4. OOP Design

### 4.1 Classes, Attributes, and Methods

#### 4.1.1 Class Structure

```text
Exception
└── ValidationError                (database.py)

Record (abstract base class)       (database.py – row from SQLite, read-only data + describe())
├── MenuItem                       (a dish: can it be ordered? how many?)
└── Order                          (an order + its lines: complete / cancel / refund rules)

Database                           (database.py – all SQL lives here, no PyQt code;
                                    returns MenuItem and Order objects)

QWidget
├── LoginPage, PasswordField       (main.py)
├── StudentShell                   (student.py – student window, owns the cart)
│   └── pages: HomePage, MenuPage, CartPage, OrdersPage, AccountPage
├── AdminShell                     (admin.py – staff window)
│   └── pages: DashboardPage, MenuManagement, OrderManagement
├── HBarChart, VBarChart           (dashboard.py – custom-painted charts)
├── ChipBar, Toast(QLabel)         (widgets.py)
QFrame ─ ItemCard, StatCard
QScrollArea ─ ItemGrid
QDialog ─ ForgotPasswordDialog, RegisterDialog, PaymentDialog, OrderPlacedDialog,
          OrderDetailsDialog, ItemDialog, ItemDetailsDialog
QMainWindow ─ MainWindow           (main.py – holds a QStackedWidget: login ↔ shell)
```

**Explanation:** The program is split in layers. `Database` is the data layer: it is the only class that talks to SQLite, so it can be unit tested without opening any window. The `QWidget`/`QDialog` subclasses are the presentation layer: each screen is one class that builds its controls, connects signals, calls `Database`, and shows the result. `StudentShell` and `AdminShell` act as controllers: they hold the logged-in user and pass the `Database` object to their pages. Keeping SQL out of the GUI classes makes each class easier to understand and to test.

#### 4.1.2 Class Responsibilities

| Class | Key attributes | Important methods | Responsibility |
|---|---|---|---|
| `Database` | `conn`, `prep_seconds` | `authenticate()`, `register_student()`, `reset_password()`, `list_items()`, `add_item()`, `update_item()`, `place_order()`, `cancel_order()`, `mark_order_completed()`, `dashboard_stats()` | All SQLite access and all business rules (validation, status changes, payment status) |
| `ValidationError` | message | – | Carries a user-friendly message from the data layer to the GUI |
| `Record` (abstract) | `_data` (private dict) | `__getitem__()`, `get()`, `to_dict()`, abstract `describe()` | Common base for rows read from SQLite; cannot be created directly |
| `MenuItem(Record)` | `id`, `name`, `price`, `is_available`, `is_best_seller` (read-only properties) | `check_orderable(qty)`, `price_label`, `describe()` | A menu dish: knows if it is Sold Out and the 1–10 quantity rule |
| `Order(Record)` | `status`, `payment_status`, `total_qty`, lines in `items` | `check_cancellable()`, `check_completable()`, `payment_status_after_cancel()`, `describe()` | An order: knows when it can be cancelled or completed and whether a cancel means Refunded or just Cancelled |
| `MainWindow` | `db`, `stack`, `login_page`, `shell` | `show_shell()`, `logout()` | Creates the `Database`, switches between login and the student/staff shell |
| `LoginPage` | `student_id`, `password_field`, `error` | `login()`, `forgot_password()`, `register()` | Login screen (centered UM logo and card) |
| `StudentShell` | `db`, `user`, `cart` (dict), `timer`, `toast` | `add_to_cart()`, `change_qty()`, `cart_total()`, `check_notifications()`, `go()` | Student window: navigation, cart state, polling for "ready" orders |
| `CartPage` / `PaymentDialog` | payment combo / `gcash`, `channel` | `place_order()` / `pay()` | Checkout and payment confirmation |
| `OrdersPage` | chips filter | `cancel_order()`, `refresh()` | Order history, order details and cancel with confirmation |
| `AdminShell` | tabs, `timer` | – | Staff window with Dashboard, Menu Management, Orders tabs |
| `MenuManagement` / `ItemDialog` | table, filters / form fields | `add_item()`, `edit_item()`, `toggle_item()` / `save()` | Staff CRUD for menu items |
| `HBarChart`, `VBarChart` | `rows`, `fmt` | `set_data()`, `paintEvent()` | Draw dashboard charts with `QPainter` |
| `ItemCard`, `ItemGrid` | `item` | `show_items()`, signal `add_clicked` | Show a menu item (photo, price, tag, Add button) |

#### 4.1.3 Classes, Constructors, and Objects

A class describes a kind of object; the `__init__()` method is its constructor and sets up the object's attributes. The `Database` constructor opens the file, turns on foreign-key checking, creates the tables and seeds the sample data. Passing a different `path` (such as `":memory:"`) gives the unit tests a clean database each time:

```python
class Database:
    def __init__(self, path=DB_PATH, prep_seconds=PREP_SECONDS):
        self.prep_seconds = prep_seconds
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_tables()
        self._seed()
```

Objects are created when the program runs. `MainWindow.__init__` makes **one** `Database` object and gives it to every page, so the whole application shares a single connection:

```python
self.db = Database()
self.login_page = LoginPage(self.db, self.show_shell)
```

The data classes are created by `Database`: `get_item()` and `list_items()` return `MenuItem` objects, and `get_order()`, `list_orders()` and `place_order()` return `Order` objects. The `Order` constructor takes the order row plus its lines:

```python
class Order(Record):
    def __init__(self, data, items):
        super().__init__(data)
        self._data["items"] = [dict(line) for line in items]
```

`show_shell()` creates a `StudentShell` or `AdminShell` object depending on the role of the user that logged in. Dialogs such as `PaymentDialog(method, total)` are created on demand and discarded afterward; their constructor builds a different form for each payment method.

### 4.2 Encapsulation, Inheritance, and Polymorphism

#### 4.2.1 Encapsulation

`Database` hides how data is stored. The GUI never writes SQL; it calls methods such as `place_order()`. Helper methods that should only be used inside the class start with an underscore (`_create_tables`, `_seed`, `_insert_order`, `_insert_user`, `_check_item`). Passwords are never stored in plain text: the class stores a random `salt` and a PBKDF2 hash, and only `authenticate()` compares them.

```python
def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
```

The row classes protect their data too. `Record` keeps the values in a private dictionary `_data`, and `MenuItem` and `Order` expose them only through **read-only properties**. Assigning `item.price = 1` raises `AttributeError` (this is checked by a unit test). The rules about an object also live inside it: whether a dish can be ordered is decided by `MenuItem.check_orderable()`, and whether an order can be cancelled by `Order.check_cancellable()`, not by the GUI.

```python
class MenuItem(Record):
    @property
    def price(self):
        return self._data["price"]

    def check_orderable(self, qty):
        if not self.is_available:
            raise ValidationError(f"Sorry, {self.name} is currently Sold Out!")
        if not 1 <= qty <= MAX_QTY:
            raise ValidationError(f"You can order 1 to {MAX_QTY} of {self.name}.")
```

The cart is also encapsulated: `StudentShell.cart` is changed only through `add_to_cart()`, `change_qty()` and `remove_from_cart()`, which enforce the maximum of 10 per item.

*Honest note:* Python's single underscore (`_data`, `_insert_order`) is only a naming convention, not enforced protection, and I did not use name mangling (`__attr`). The properties are read-only, but someone could still reach `_data` on purpose. The user row (`authenticate()`) and the cart are still plain dictionaries.

#### 4.2.2 Inheritance

Every screen inherits from a PyQt class and reuses its behavior, adding only what is specific to QuickBite. For example `PaymentDialog` inherits `QDialog` (window, modal `exec()`, `accept()`/`reject()`), and calls `super().__init__(parent)` first:

```python
class PaymentDialog(QDialog):
    def __init__(self, method, total, parent=None):
        super().__init__(parent)
        self.method = method
        self.setWindowTitle("Confirm order")
```

The program also has its own two-level hierarchy for data. `Record` is the base class: it stores a row and provides `record["column"]`, `get()` and `to_dict()`. `MenuItem` and `Order` **inherit** all of that and add only their own rules, and `Order` calls `super().__init__(data)` before adding its lines:

```python
class Record(ABC):
    def __init__(self, data):
        self._data = dict(data)

class MenuItem(Record): ...
class Order(Record): ...
```

`ValidationError(Exception)` is a custom exception class, so the GUI can catch it with `except ValidationError` without also catching real programming errors. `MainWindow(QMainWindow)`, `ItemCard(QFrame)`, `ItemGrid(QScrollArea)` and `Toast(QLabel)` follow the same idea.

Because `Record` supports `record["name"]` like a dictionary, the screens written earlier work unchanged with the new classes.

#### 4.2.3 Polymorphism and Abstraction

**Polymorphism.** `HBarChart` and `VBarChart` both inherit `QWidget` and both override `paintEvent()` with different drawing code. Qt calls `paintEvent()` on whichever widget needs repainting without caring which chart it is, and the dashboard calls `set_data(rows)` on either chart in the same way:

```python
class HBarChart(QWidget):          # horizontal bars (top items)
    def paintEvent(self, event): ...
class VBarChart(QWidget):          # vertical bars (sales per day)
    def paintEvent(self, event): ...

chart.set_data(rows)               # same call, different drawing
```

The data classes show polymorphism as well. `MenuItem` and `Order` both implement `describe()`, and the caller uses the same call on either object:

```python
tea.describe()    # "D1 | Iced Tea | ₱25.00 | Available"      (MenuItem)
order.describe()  # "QB-00125 | Preparing | GCash (Paid) | ₱25.00"   (Order)
```

In the same way, every dialog is opened with the same `dialog.exec()` call, but each class implements its own `save()` or `pay()` with different rules.

**Abstraction.** Each page uses `Database` through a small set of methods and does not know the table layout. For example, `CartPage.place_order()` only calls `db.place_order(user_id, cart, method)`; how rows are inserted into `orders` and `order_items` is hidden. `Record` is also an **abstract base class** (it uses Python's `abc` module): its abstract `describe()` method forces every subclass to provide one, and `Record({})` raises `TypeError` because an abstract class cannot be created directly (checked by a unit test).

### 4.3 How the Classes Collaborate: Placing an Order

1. `CartPage.place_order()` reads the selected payment method and opens `PaymentDialog(method, total)`.
2. `PaymentDialog.pay()` validates the GCash number with `validate_gcash_number()` (only for GCash) and accepts the dialog.
3. `CartPage` calls `Database.place_order(user_id, cart, method)`.
4. `Database.place_order()` checks the cart is not empty and the method is valid. For every cart line it gets a `MenuItem` with `get_item()` and calls `item.check_orderable(qty)`, which raises `ValidationError` if the item is Sold Out or the quantity is not 1–10.
5. `_insert_order()` inserts one `orders` row and the `order_items` rows, and the order number `QB-xxxxx` is generated. `commit()` saves it, and `get_order()` returns the new `Order` object.
6. `CartPage` clears the cart, shows `OrderPlacedDialog`, and opens the Orders page. Any `ValidationError` is shown in a `QMessageBox` instead.
7. Later, `StudentShell.check_notifications()` (a `QTimer`) calls `Database.pop_ready_notifications()` and shows a toast once.

---

## 5. SQLite Database Design

### 5.1 Tables and Relationships

#### 5.1.1 Database Overview

**Database file:** `quickbite.db` (created automatically beside `database.py` on first run)
**Tables:** `users`, `menu_items`, `orders`, `order_items`

```text
users (1) ────────< orders (1) ────────< order_items
  id (PK)             id (PK)              id (PK)
                      user_id (FK→users)   order_id (FK→orders, ON DELETE CASCADE)

menu_items  (stand-alone catalogue; order_items stores a copy of name/price at order time)
```

One user can place many orders, and one order has many lines. `order_items` copies the item **name and price at the time of ordering** instead of referencing `menu_items`. This was a deliberate choice: when staff later change a price or rename an item, old orders and the dashboard totals do not change.

#### 5.1.2 Data Dictionary

**Table `users`**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Internal id |
| student_id | TEXT | UNIQUE, NOT NULL | Login name (student ID, or `admin`) |
| name | TEXT | NOT NULL | Full name |
| email | TEXT | NOT NULL | Used to confirm "forgot password" |
| salt | TEXT | NOT NULL | Random salt for the hash |
| password_hash | TEXT | NOT NULL | PBKDF2-SHA256 hash |
| role | TEXT | NOT NULL, default `'student'` | `student` or `admin` |
| pickup | TEXT | NOT NULL, default `'Main Counter'` | Default pickup point |
| notifications | INTEGER | NOT NULL, default 1 | 1 = show "ready" toast |

**Table `menu_items`**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Internal id |
| code | TEXT | UNIQUE, NOT NULL | Item code such as `M1`, `D2` |
| name | TEXT | NOT NULL | Item name |
| category | TEXT | NOT NULL | Meals / Snacks / Drinks / Desserts |
| description | TEXT | NOT NULL, default `''` | Short description |
| price | REAL | NOT NULL | Price in pesos |
| available | INTEGER | NOT NULL, default 1 | 0 = Sold Out |
| popular | INTEGER | NOT NULL, default 0 | Shown in "Popular" |
| image_path | TEXT | NOT NULL, default `''` | Photo file path |
| best_seller | INTEGER | NOT NULL, default 0 | Shows the Best Seller tag |

**Table `orders`**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Internal id |
| ref | TEXT | UNIQUE, NOT NULL | Order number `QB-xxxxx` |
| user_id | INTEGER | NOT NULL, FOREIGN KEY → users(id) | Who ordered |
| total | REAL | NOT NULL | Order total |
| status | TEXT | NOT NULL, default `'Preparing'` | Preparing / Completed / Cancelled |
| placed_at, ready_at | TEXT | NOT NULL | Timestamps (`YYYY-MM-DD HH:MM:SS`) |
| pickup | TEXT | NOT NULL | Pickup point |
| notified | INTEGER | NOT NULL, default 0 | Was the "ready" toast shown |
| payment_method | TEXT | NOT NULL, default `'Pay at the Counter'` | Online Payment / GCash / Pay at the Counter |
| payment_status | TEXT | NOT NULL, default `'Unpaid'` | Paid / Unpaid / Refunded / Cancelled |

**Table `order_items`**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Internal id |
| order_id | INTEGER | NOT NULL, FOREIGN KEY → orders(id) ON DELETE CASCADE | Parent order |
| name | TEXT | NOT NULL | Item name at order time |
| qty | INTEGER | NOT NULL | Quantity |
| price | REAL | NOT NULL | Unit price at order time |

> **Design note:** `REAL` is used for prices to keep the prototype simple. A production system should store money as integer centavos to avoid floating-point rounding. Also, the schema has no `CHECK` constraints; value rules (price > 0, quantity 1–10) are enforced in Python by `Database`, not by SQLite (see Section 9).

#### 5.1.3 Creating Tables (actual code)

`Database._create_tables()` runs the following when the program starts. `IF NOT EXISTS` makes it safe to run every time, and a small migration loop uses `PRAGMA table_info` + `ALTER TABLE` to add newer columns to an old database file:

```python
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
    name TEXT NOT NULL, qty INTEGER NOT NULL, price REAL NOT NULL
);
-- menu_items is created the same way (columns as in the data dictionary)
""")
```

Foreign keys are off by default in SQLite, so the constructor runs `PRAGMA foreign_keys = ON` on the connection.

### 5.2 CRUD Operations and Transactions

#### 5.2.1 CRUD Operations (parameterized SQL)

| Operation | Function | SQL |
|---|---|---|
| **Create** user | `register_student()` | `INSERT INTO users (student_id, name, email, salt, password_hash, role) VALUES (?,?,?,?,?,?)` |
| **Create** menu item | `add_item()` | `INSERT INTO menu_items (code, name, category, description, price, available, popular, image_path) VALUES (?,?,?,?,?,?,?,?)` |
| **Create** order | `place_order()` | `INSERT INTO orders (...) VALUES (?,?,?,?,?,?,?,?,?,?)` then `INSERT INTO order_items (order_id, name, qty, price) VALUES (?,?,?,?)` |
| **Read** items | `list_items()` | `SELECT * FROM menu_items WHERE 1=1 [AND category=?] [AND (name LIKE ? OR …)] ORDER BY category, id` |
| **Read** orders | `get_order()`, `list_orders()` | `SELECT o.*, u.name … FROM orders o JOIN users u ON u.id=o.user_id WHERE o.id=?` |
| **Update** item | `update_item()` | `UPDATE menu_items SET name=?, category=?, description=?, price=?, available=?, image_path=? WHERE id=?` |
| **Update** availability | `set_item_available()` | `UPDATE menu_items SET available=? WHERE id=?` |
| **Update** order | `mark_order_completed()`, `cancel_order()` | `UPDATE orders SET status='Completed', payment_status='Paid', ready_at=? WHERE id=?` |
| **Update** password | `reset_password()` | `UPDATE users SET salt=?, password_hash=? WHERE id=?` |
| **Delete** | – | **Not implemented as a feature.** Menu items are deactivated ("Sold Out") instead of deleted, and orders are cancelled instead of deleted, so history stays correct. (`ON DELETE CASCADE` on `order_items` exists in the schema and was checked by hand, see 8.5.) |

Excerpt of the search query builder. Every user value goes in through a `?` placeholder, so it cannot change the SQL (prevents SQL injection):

```python
sql, args = "SELECT * FROM menu_items WHERE 1=1", []
if category and category != "All":
    sql += " AND category=?"
    args.append(category)
if keyword.strip():
    like = f"%{keyword.strip()}%"
    sql += " AND (name LIKE ? OR category LIKE ? OR description LIKE ? OR code LIKE ?)"
    args += [like, like, like, like]
```

#### 5.2.2 Connection Management

`Database.__init__` opens **one** connection (`sqlite3.connect`) when the program starts, and `MainWindow` passes that same object to every page, so there is a single connection for the whole session. `row_factory = sqlite3.Row` lets the code read columns by name. The connection is not closed explicitly; SQLite closes it when the program exits, and since every write is followed by `commit()`, nothing is lost. Tests use `":memory:"` databases, which disappear when the test ends.

#### 5.2.3 Transaction Handling During an Order

Placing an order writes to two tables, so both inserts must be saved together. `place_order()` first validates **everything** (empty cart, method, each item's existence, availability and quantity) and raises `ValidationError` *before* anything is written. Then `_insert_order()` does both inserts and the method ends with a single `self.conn.commit()`:

```python
order_id = self._insert_order(user_id, lines, now, now + timedelta(seconds=self.prep_seconds),
                              "Preparing", 0, user["pickup"], payment_method)
self.conn.commit()
return self.get_order(order_id)
```

Because nothing is written until validation has passed, a rejected order leaves the database unchanged (checked by tests `test_sold_out_item_rejected`, `test_empty_cart_rejected`). Every method that changes data ends with `commit()`.

*Honest note:* the code does not call `rollback()` itself or use `try/except sqlite3.Error` around the inserts. If SQLite raised an error in the middle of `_insert_order()`, the uncommitted partial rows would stay pending on the connection. I tested rollback manually (8.5) but this is a known weakness listed in Section 9.

#### 5.2.4 Database Error Handling

- **Expected user mistakes** raise `ValidationError` with a friendly message (for example "Price must be a number.", "That Student ID is already registered.", "Sorry, Lumpia Rice is currently Sold Out!"). The GUI catches only this exception and displays the message.
- **Constraint errors** (`sqlite3.IntegrityError` for a duplicate student ID or an order with a non-existent user) are prevented by checking first, and are also enforced by SQLite itself (`UNIQUE`, `FOREIGN KEY`). Manual check output is shown in 8.5.
- **Information leaks:** `reset_password()` returns the same message for an unknown ID, a wrong e-mail and a staff account, so it does not reveal which IDs exist.

---

## 6. PyQt GUI Design and Integration

### 6.1 Screens and Purpose

| # | Screen (class) | Purpose |
|---|---|---|
| 1 | Login (`LoginPage`) | Centered UM seal and login card; show/hide password, forgot password, create account |
| 2 | Home (`HomePage`) | Search, category chips, Best Sellers and menu preview |
| 3 | Menu (`MenuPage`) | Full menu grid with photos, search and category/availability filters |
| 4 | Cart (`CartPage`) | Edit quantities, choose payment method, place order |
| 5 | Payment dialog (`PaymentDialog`) | Confirm order; GCash number or card/bank choice; counter instructions |
| 6 | Orders (`OrdersPage`) | Order history with status, details and Cancel order |
| 7 | Account (`AccountPage`) | Edit name, default pickup point, notification switch, log out |
| 8 | Staff Dashboard (`DashboardPage`) | Stat cards and bar charts |
| 9 | Staff Menu Management (`MenuManagement`, `ItemDialog`) | Add / edit / view / activate items |
| 10 | Staff Orders (`OrderManagement`) | List all orders, Mark as Completed |

### 6.2 GUI Components

| PyQt component | Where and why |
|---|---|
| `QMainWindow` + `QStackedWidget` | Main window switches between login and the logged-in shell |
| `QLineEdit` | Student ID, password, search boxes, price, GCash number |
| `QPushButton` | Actions; "chip" buttons (checkable) for category filters; qty +/− |
| `QComboBox` | Payment method, pickup point, category and status filters |
| `QTableWidget` | Staff menu and order tables (alternating rows, `UserRole` holds the item id) |
| `QDialog` / `QMessageBox` | Payment, item form, confirmations (cancel order) and warnings |
| `QScrollArea` + `QGridLayout` | Scrolling grid of `ItemCard` widgets |
| `QLabel` + `QPixmap` | Food photos (scaled, cropped, rounded with `QPainter`) |
| `QTimer` | Poll for "ready" orders and refresh staff screens |
| `QPainter` (custom `paintEvent`) | Dashboard charts |
| `QVBoxLayout` / `QHBoxLayout` / `QGridLayout` | All layouts |
| Qt style sheet (`styles.py`) | Dark theme with UM red and gold, one place for all colors |

### 6.3 Signals, Slots, and Event Handling

A signal is emitted when something happens (a click); a slot is the function that responds. Examples from the code:

```python
# main.py – pressing Enter in the password box, or clicking Log in
self.password.returnPressed.connect(self.login)
login.clicked.connect(self.login)

# student.py – the qty buttons pass the item id with a lambda
plus.clicked.connect(lambda: self.shell.change_qty(item["id"], +1))

# admin.py – live search: refresh the table on every keystroke
self.search.textChanged.connect(self.refresh)

# widgets.py – ItemCard defines its own signal; the page connects to it
button.clicked.connect(lambda: self.add_clicked.emit(item["id"]))
self.grid.add_clicked.connect(shell.add_to_cart)

# timers
self.timer.timeout.connect(self.check_notifications)
```

`ItemCard` does not know about the cart. It only emits `add_clicked(item_id)`, and the page decides what happens. That keeps the card reusable on both the Home and Menu pages.

### 6.4 Input Validation and Error Presentation

| Where | Rule | How it is shown |
|---|---|---|
| Login | Wrong ID or password | Red label "Incorrect Student ID or password." |
| Register | ID required, valid e-mail, password ≥ 6, ID not already used | Red label inside the dialog |
| Forgot password | ID + e-mail must match; passwords must match; length ≥ 6 | Red label inside the dialog |
| Item form (staff) | Name required; price must be a number > 0; valid category | Red label inside the dialog |
| GCash payment | 11 digits starting `09` (or `+639…`) | Red label inside the payment dialog |
| Cart | Max 10 per item; sold-out buttons disabled | Toast message |
| Place order / cancel order | Business rule violations | `QMessageBox.warning` with the `ValidationError` message |

### 6.5 Flow from User Action to Database and Back

```text
user clicks "Place Order"
  → CartPage.place_order()              (PyQt event handler / slot)
  → PaymentDialog (confirm / validate GCash)
  → Database.place_order()              (business rules in Python)
  → SQLite: INSERT orders, INSERT order_items, COMMIT
  → returns the order dict
  → GUI feedback: OrderPlacedDialog → Orders page   (or QMessageBox on ValidationError)
```

### 6.6 Screenshots from the Running Application

All pictures are in `screenshots/` and are collected in the PDF submitted with this report.

| Figure | File | Shows |
|---|---|---|
| 1 | `01_login.png` | Centered login |
| 2 | `02_home.png` | Student home with Best Sellers |
| 3 | `03_menu.png` | Menu with photos; Sold Out item disabled |
| 4 | `04_cart.png` | Cart and payment choice |
| 5 | `05_orders.png` | Orders with status and payment status |
| 6 | `06_account.png` | Account page |
| 7 | `07_staff_menu.png` | Staff Menu Management |
| 8 | `08_staff_item_dialog.png` | Item form with "Item name is required." |
| 9 | `09_payment_gcash.png` | GCash payment dialog |
| 10 | `10_dashboard.png` | Staff dashboard |
| 11 | `11_forgot_password.png` | "The two passwords do not match." |
| 12 | `12_login_error.png` | Wrong-password message |
| 13 | `13_register_duplicate_id.png` | Duplicate student ID rejected |
| 14 | `14_gcash_invalid_number.png` | Invalid GCash number rejected |
| 15 | `15_pay_at_counter.png` | Pay at the Counter instructions |
| 16 | `16_order_placed.png` | Order placed confirmation (Unpaid) |

Example (Figure 3, menu with photos):

![Menu](screenshots/03_menu.png)

*How the screenshots were made:* the widgets are created by a script, filled with sample or test input, and saved with `widget.grab()` against an in-memory database. They show the real screens and styles, but they were not taken by clicking through the program by hand.

---

## 7. Implemented Functions

| Function | Responsibility | Layer |
|---|---|---|
| `authenticate()` | Verify ID and password hash | Database |
| `register_student()` / `reset_password()` | Create account / reset password with e-mail check | Database |
| `list_items()` | Search and filter menu | Database |
| `add_item()` / `update_item()` / `set_item_available()` | Staff menu maintenance | Database |
| `place_order()` | Validate cart and save order; returns an `Order` | Database |
| `MenuItem.check_orderable()` | Sold-out and 1–10 quantity rule | `MenuItem` |
| `cancel_order()` | Cancel own Preparing order; Paid → Refunded, Unpaid → Cancelled | Database (uses `Order.check_cancellable()` and `Order.payment_status_after_cancel()`) |
| `mark_order_completed()` / `refresh_statuses()` | Staff completion / automatic completion after the prep time | Database |
| `pop_ready_notifications()` | Return newly completed orders once | Database |
| `dashboard_stats()` | Sales totals, top items, sales by payment method, daily sales (cancelled orders excluded) | Database |
| `validate_gcash_number()` | Check GCash format | Database module |
| `add_to_cart()`, `change_qty()`, `cart_total()` | Cart rules | `StudentShell` |
| `check_notifications()` | Show "ready" toast | `StudentShell` |
| `item_picture()`, `seal_label()` | Load/scale/round images | `widgets.py` |
| `paintEvent()` | Draw charts | `dashboard.py` |

### 7.1 Complete Transaction: Student Orders and Cancels

1. The student logs in with `2026-12345`. `authenticate()` returns the user and `MainWindow.show_shell()` opens `StudentShell`.
2. On the Menu page the student clicks **Add** on *Iced Tea* twice. `ItemCard` emits `add_clicked`; `StudentShell.add_to_cart()` raises the quantity to 2 and shows a toast. The Cart badge shows the count.
3. In **Cart** the student keeps the payment method "Pay at the Counter" and clicks **Place Order**.
4. `PaymentDialog` explains "Show your order number at the counter and pay ₱50.00 there" and the student clicks **Confirm order**.
5. `Database.place_order()` validates and inserts the order: status *Preparing*, payment status *Unpaid*, order number e.g. `QB-00125`.
6. `OrderPlacedDialog` shows the number and the estimated preparation time. The Orders page lists the order.
7. If the student changes their mind, **Cancel order** asks for confirmation, then `cancel_order()` sets the status to *Cancelled* (and payment status *Cancelled*, since nothing had been paid).
8. Otherwise, after the preparation time, `refresh_statuses()` sets the order to *Completed*/*Paid* and `check_notifications()` shows "Order … is ready!" **once** (the `notified` flag).

### 7.2 Order and Payment Status Rules

| Event | status | payment_status |
|---|---|---|
| Placed with Online Payment or GCash | Preparing | Paid (simulated) |
| Placed with Pay at the Counter | Preparing | Unpaid |
| Prep time passes or staff marks completed | Completed | Paid |
| Cancelled while Preparing, was Paid | Cancelled | Refunded |
| Cancelled while Preparing, was Unpaid | Cancelled | Cancelled |
| Cancel a Completed or already Cancelled order | rejected with `ValidationError` | – |

---

## 8. Testing, Debugging, and Results

### 8.1 Test Environment

- Python 3.11.18 (project `.venv`); PyQt6 6.12.1 (Qt 6.12.0); SQLite 3.53.1
- Windows 11 Pro 10.0.26200; PyCharm 2026.3.1
- Automated tests: `python -m unittest -v` in the `quickbite` folder (`test_database.py`, one `QuickBiteTests` class; each test uses a fresh in-memory database)
- Test date: 2026-12-09

### 8.2 Automated Test Run (actual output)

```text
Ran 28 tests in 7.490s

OK
```

All 28 tests passed (25 earlier ones plus 3 new ones for the `MenuItem` and `Order` classes). The individual tests, run verbosely, were: `test_add_item_bad_price`, `test_add_item_normal`, `test_add_item_without_name`, `test_cancel_paid_order_is_refunded`, `test_cancel_preparing_order`, `test_cancelled_order_never_completes_or_notifies`, `test_cannot_cancel_someone_elses_order`, `test_cannot_cancel_twice_or_after_completed`, `test_dashboard_stats_ignore_cancelled`, `test_empty_cart_rejected`, `test_filter_category_and_availability`, `test_gcash_number_validation`, `test_login_normal`, `test_login_wrong_password`, `test_order_becomes_completed_and_notifies_once`, `test_payment_methods`, `test_place_order_normal`, `test_quantity_boundary`, `test_register_validation`, `test_reset_password_invalid`, `test_reset_password_normal`, `test_search_found_and_not_found`, `test_sold_out_item_rejected`, `test_toggle_availability`, `test_two_best_sellers`, and the three new tests `test_menu_item_class`, `test_order_class` and `test_polymorphic_describe_and_abstract_base` (each ending in `ok`). The full log is in the PDF (last page).

### 8.3 Test Matrix

Types: **N** = normal, **B** = boundary, **I** = invalid input. "Unit test" means a passing test in `test_database.py`. "Script" means I drove the real widget from a script and checked the result or screenshot (not clicked by hand).

| Test ID | Type | Feature / Scenario | Input or precondition | Expected result | Observed actual result | Status | Evidence |
|---|---|---|---|---|---|---|---|
| T01 | N | Login, valid | `2026-12345` / `student123` | User returned | Returned the student record | Pass | `test_login_normal` |
| T02 | I | Login, wrong password | `2026-12345` / `wrong` | `None`; red message | `None`; message "Incorrect Student ID or password." shown | Pass | `test_login_wrong_password`; Fig. 12 |
| T03 | I | Register duplicate ID / bad e-mail | ID `2026-12345`; e-mail `not-an-email` | `ValidationError` each time | Both rejected; message "That Student ID is already registered." shown | Pass | `test_register_validation`; Fig. 13 |
| T04 | N | Staff adds menu item | "Spaghetti", Meals, price `55` | Item saved | Item saved with correct name and price | Pass | `test_add_item_normal` |
| T05 | I | Item with empty name | name `"   "` | "Item name is required." | Message raised and shown in the dialog | Pass | `test_add_item_without_name`; Fig. 8 |
| T06 | I/B | Bad prices | `abc`, `0`, `-5`, empty | `ValidationError` for each | All four rejected | Pass | `test_add_item_bad_price` |
| T07 | N/I | Search found / not found | `rice` / `zzzz` | Matches / empty list | Rice items returned / empty list | Pass | `test_search_found_and_not_found` |
| T08 | N | Place order | 2 × Iced Tea, Pay at the Counter | Total ₱50.00, Preparing, ref `QB-…` | Total ₱50.00, Preparing, ref `QB-00125`, Unpaid | Pass | `test_place_order_normal`; Fig. 16 |
| T09 | B | Quantity boundary | qty 10, then qty 11 | 10 accepted, 11 rejected | 10 accepted; 11 raised `ValidationError` | Pass | `test_quantity_boundary` |
| T10 | I | Sold-out item | 1 × Lumpia Rice (Sold Out) | Rejected | `ValidationError` "…currently Sold Out!" | Pass | `test_sold_out_item_rejected` |
| T11 | I | Empty cart | `place_order(user, {})` | Rejected | "Your cart is empty. Add something first!" | Pass | `test_empty_cart_rejected` |
| T12 | N | Payment status by method | Order with each method | Online/GCash Paid; Counter Unpaid | As expected | Pass | `test_payment_methods` |
| T13 | I | Unknown payment method | `"Bitcoin"` | Rejected | `ValidationError` | Pass | `test_payment_methods` |
| T14 | B | GCash number | 11 digits `09…`; 10, 12 digits; `08…`; letters | Only valid format accepted; `+639…` converted | Only the valid formats accepted | Pass | `test_gcash_number_validation`; Fig. 14 |
| T15 | N | Cancel Paid order | Cancel a Preparing GCash order | Cancelled + Refunded | As expected | Pass | `test_cancel_paid_order_is_refunded` |
| T16 | I | Cancel twice / after completed / someone else's | Call `cancel_order` | `ValidationError` | Rejected in all three cases | Pass | `test_cannot_cancel_twice_or_after_completed`, `test_cannot_cancel_someone_elses_order` |
| T17 | N | "Ready" notification once | `prep_seconds = 0`; call twice | First call returns order, second empty | As expected | Pass | `test_order_becomes_completed_and_notifies_once` |
| T18 | N | Dashboard ignores cancelled orders | Order, check, cancel, check | Sales rise, then return; Cancelled count 1 | As expected | Pass | `test_dashboard_stats_ignore_cancelled` |
| T19 | I/B | Forgot password | Wrong e-mail; 5- vs 6-char password | Wrong e-mail rejected; 5 rejected, 6 accepted | As expected | Pass | `test_reset_password_*`; Fig. 11 |
| T20 | N | Data persists after restart | Place order, close the connection, reopen the same file | Order still there | Orders before = 3, after reopening = 3; order `QB-00125` found | Pass | Manual script (8.5) |
| T21 | N | Payment dialog, Pay at the Counter | Cart → Pay at the Counter | Shows counter instructions and "Confirm order" | Screen matches | Pass (script) | Fig. 15 |
| T22 | N/B | `MenuItem` class | Iced Tea; qty 10 and 11; Lumpia Rice (Sold Out); `item.price = 1` | `is_available` True; 10 OK, 11 rejected; Sold Out rejected; assigning a read-only property fails | As expected (`ValidationError`, `ValidationError`, `AttributeError`) | Pass | `test_menu_item_class` |
| T23 | N | `Order` class | GCash order of 3 and a Pay at the Counter order | Status Preparing, Paid, `total_qty` 3; Paid → Refunded, Unpaid → Cancelled; Completed order cannot be cancelled | As expected | Pass | `test_order_class` |
| T24 | N/I | Inheritance and abstract base | `describe()` on both classes; `Record({})` | Each class gives its own text; the abstract class cannot be created | As expected (`TypeError` for `Record`) | Pass | `test_polymorphic_describe_and_abstract_base` |
| T25 | N | Cancel button + confirmation in the GUI | Orders → Cancel order → Yes | Toast "Order … was cancelled." | **Not tested by hand yet.** Only the database method is tested | Pending | – |

**Summary:** 24 of 25 cases pass; 1 (T25, the GUI cancel button) is pending a hand test. No case failed in the final run.

### 8.4 Debugging Investigation 1: "Best Seller" label invisible

**Symptom.** After I changed to the dark theme, the screenshot of the Home page showed the Best Seller tag as an empty gold box: the text could not be read. The data was correct (`best_seller=1` for two items).

**Investigation.** The tag is a `QLabel` with the object name `tagBest`, styled in `styles.py` with a gold background and dark text. Since the label existed and had a box, the problem had to be in the styling and not in the data, so I read the style sheet. It also had a general rule `QFrame#card QLabel { color: … }` written for card text. Because a rule with a descendant selector is more specific than `QLabel#tagBest`, it took over and made the text the same color as the background.

**Correction.** I removed the general `QFrame#card QLabel` rule and left the colors on each specific label.

**Retest.** I generated the Home and Menu screenshots again. The "Best Seller" and "Sold Out" tags now show readable text (Fig. 2 and 3). The unit tests were run again afterward and still pass, since this was a style-only change.

### 8.5 Verification Investigation 2: persistence, foreign keys, cascade, rollback

No defect was found here. I wrote a short script that used a temporary database file to check the behaviors that the report claims. Actual output:

```text
persist: orders before close = 3 after reopen = 3 | ref QB-00125 found: True
FK enforced: FOREIGN KEY constraint failed
UNIQUE enforced: UNIQUE constraint failed: users.student_id
cascade: order_items before 1 after 0
rollback restores order: 1
pwd stored hash len: 64 plain stored? False
real db payment methods: [('Online Payment', 2), ('Pay at the Counter', 8)]
```

What it shows: data survives closing and reopening the file; an order for a user that does not exist is refused (foreign key on); a duplicate student ID is refused (UNIQUE); deleting an order removes its `order_items` (cascade); `rollback()` undoes an uncommitted delete; passwords are stored only as a 64-character hash. The last line is from my real `quickbite.db`: after the payment change from "Cash on Delivery" to "Pay at the Counter", the migration line in `_seed()` converted the old rows, and no "Cash on Delivery" rows remain.

---

## 9. Conclusion and Limitations

**Conclusion.** QuickBite meets its objectives: students can browse a photo menu, place and cancel orders with three simulated payment methods, and be notified when an order is ready; staff can manage the menu and orders and read a sales dashboard. The code uses OOP (an abstract `Record` base class with `MenuItem` and `Order` subclasses, a data-layer class, a custom exception, and many classes that inherit from PyQt widgets), SQLite (four related tables with primary keys, foreign keys, unique constraints, parameterized CRUD and commits) and PyQt6 (signals/slots, layouts, dialogs, custom painting, timers). All 28 automated tests pass.

**Limitations (not implemented or not verified):**

- **Payments are simulated.** There is no real GCash, card or bank connection, and "refunded" is only a label.
- **No real e-mail** is sent for "forgot password"; the e-mail is only compared with the one on file.
- **No delete feature** for menu items or orders (items are deactivated, orders cancelled). Only create, read and update are implemented as features.
- **The class design is still small.** `MenuItem` and `Order` are real classes, but the user, the cart and the order lines are still plain dictionaries, and encapsulation partly relies on naming convention (`_data`).
- **Transactions:** there is no explicit `try/except` + `rollback()` around multi-statement writes; correctness relies on validating before writing.
- **No `CHECK` constraints** in the schema; price and quantity rules are enforced in Python. Prices are stored as `REAL`.
- **Single user at a time.** One SQLite connection, no concurrency control; order "ready" time is a demo countdown (60 s, set by `QUICKBITE_PREP_SECONDS`), not a real kitchen status.
- **Screenshots** were rendered by script, and the cancel-button GUI test (T25) was not clicked by hand.
- **Staff accounts** exist only as seeded data (`admin`); there is no screen to create staff.

**Future enhancements (not yet implemented):** real payment integration, e-mail verification, `User` and `OrderLine` classes, `CHECK` constraints and explicit rollback, receipts, and a staff-account screen.

## 10. References

- Python Software Foundation. *Python documentation*. https://docs.python.org/3/
- Python Software Foundation. *sqlite3 — DB-API 2.0 interface for SQLite databases*. https://docs.python.org/3/library/sqlite3.html
- Python Software Foundation. *hashlib – `pbkdf2_hmac`*. https://docs.python.org/3/library/hashlib.html
- Riverbank Computing. *PyQt6 documentation*. https://www.riverbankcomputing.com/static/Docs/PyQt6/
- The Qt Company. *Qt 6 documentation (Widgets, Style Sheets, Signals & Slots)*. https://doc.qt.io/qt-6/
- SQLite. *Foreign key support*. https://www.sqlite.org/foreignkeys.html
- Food photographs: free-license images from Wikimedia Commons; the authors and licenses are listed in `assets/food/CREDITS.md`.
- The University of Mindanao seal is used for this school project only.
- The lab handouts for Exam 3 (student instructions and the sample technical documentation) were used as the guide for the structure. The code and the report text are my own work, with AI assistance (Claude) for code generation and documentation drafting, which I reviewed and ran.

## Appendix A. Project Layout

```text
quickbite/
├── main.py            # entry point, MainWindow, LoginPage, Register/Forgot dialogs
├── database.py        # Database, Record/MenuItem/Order classes, schema, CRUD, business rules (no PyQt)
├── student.py         # StudentShell and student pages, PaymentDialog
├── admin.py           # AdminShell, MenuManagement, OrderManagement, ItemDialog
├── dashboard.py       # DashboardPage, HBarChart, VBarChart, StatCard
├── widgets.py         # ItemCard, ItemGrid, ChipBar, Toast, image helpers
├── styles.py          # dark UM red/gold style sheet
├── test_database.py   # 28 unit tests
├── quickbite.db       # SQLite database (created on first run)
├── assets/            # UM seal, food photos (food/CREDITS.md)
└── docs/              # this report, test cases, flowcharts, screenshots/
```

**Run:** `python main.py`   **Demo logins:** student `2026-12345` / `student123`; staff `admin` / `admin123`
