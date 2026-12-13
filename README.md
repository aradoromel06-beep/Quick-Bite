# QuickBite – UM Campus Canteen Ordering System (PyQt6 + SQLite)

## Setup (PyCharm)
1. Open the `quickbite` folder as a project in PyCharm and create a venv (Python 3.10+).
2. Terminal: `pip install -r requirements.txt`
3. Run `main.py`. The SQLite file `quickbite.db` is created automatically with sample data.
   (Delete `quickbite.db` to reset the data.)

## Demo accounts
| Role | ID | Password |
|---|---|---|
| Student | `2026-12345` | `student123` |
| Staff | `admin` | `admin123` |

Set `QUICKBITE_PREP_SECONDS` (default 60) to change the order countdown for demos.

## Files
| File | Purpose |
|---|---|
| `database.py` | SQLite tables, validation, ordering logic (no GUI code) |
| `student.py` | Home, Menu, Cart, Orders, Account screens |
| `admin.py` | Staff: menu management (add/edit/view/activate), order management |
| `widgets.py`, `styles.py` | Shared widgets and maroon theme |
| `receipts.py` | Saves, reads and updates order receipts as `.txt` files in `receipts/` |
| `test_database.py`, `test_receipts.py` | Unit tests – run `python -m unittest -v` |

## Features added over the console version
- Real GUI, persistent SQLite storage (orders and menu survive restarts)
- Login with hashed passwords, student registration, staff role
- Menu cards with images, search, category filter, sold-out blocking
- Cart with +/−, remove, clear, max 10 per item, order confirmation
- Order tracking with auto Preparing → Completed and "ready" toast notification
- Staff screen implementing the Service Management test cases (SRV_001–SRV_006)

## Cancel, best sellers, payment, dashboard
- **Cancel order:** a customer can cancel an order while it is still *Preparing* (Orders tab → Cancel order). Completed orders cannot be cancelled. A paid online order becomes *Refunded*.
- **Best Sellers:** Chicken Adobo Rice and Halo-Halo (change them in `BEST_SELLERS` in `database.py`). Shown on Home with a "Best Seller" tag.
- **Payment methods:** choose Online Payment or Pay at the Counter (pay when you pick up, like at a fast-food counter) in the Cart. Online Payment then offers GCash, Maya, PayPal or Atome Card. GCash and Maya numbers are validated (09XXXXXXXXX). Online payments are simulated as Paid; there is no real payment gateway.
- **Staff dashboard:** log in as `admin` → Dashboard tab: sales, order counts, 7-day chart, top items, sales per payment method (`dashboard.py`).
- Old `quickbite.db` files are upgraded automatically.

- **Login:** a Show/Hide button reveals the password, and *Forgot password?* resets a student's password when the Student ID and registered e-mail match (prototype: no e-mail is sent; staff accounts cannot be reset this way).
