"""Student side of QuickBite: Home, Menu, Cart, Orders, Account."""
import sqlite3
from datetime import datetime

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QInputDialog,
                             QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea,
                             QStackedWidget, QVBoxLayout, QWidget)

from database import (CATEGORIES, CHECKOUT_METHODS, DEFAULT_PAYMENT, MAX_QTY, ONLINE_CHANNELS,
                      PICKUP_POINTS, WALLETS, ValidationError, parse_dt, validate_wallet_number)
from receipts import ReceiptError, open_receipt, save_receipt
from widgets import ChipBar, ItemGrid, Toast, clear_layout, make_label, money, seal_label


def page_layout(widget, margin=18):
    widget.setObjectName("page")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(10)
    return layout


class HomePage(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.setObjectName("page")
        content = QWidget()  # the Home content scrolls so nothing is squeezed on small windows
        layout = page_layout(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setWidget(content)
        outer.addWidget(scroll)
        self.greeting = make_label("", "title")
        layout.addWidget(self.greeting)

        self.search = QLineEdit(placeholderText="🔍  What are you craving?")
        self.search.returnPressed.connect(
            lambda: shell.open_menu(keyword=self.search.text()))
        layout.addWidget(self.search)

        banner = QFrame(objectName="banner")
        b = QVBoxLayout(banner)
        b.addWidget(make_label("LUNCH BREAK"))
        self.banner_text = make_label("", wrap=True)
        self.banner_text.setStyleSheet("font-size:16px; font-weight:700; color:white; background:transparent;")
        b.addWidget(self.banner_text)
        specials = QPushButton("Today's specials  →", objectName="ghost")
        specials.clicked.connect(lambda: shell.open_menu(category="Meals"))
        b.addWidget(specials, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(banner)

        layout.addWidget(make_label("Find your favourite", "section"))
        chips = QHBoxLayout()
        for name in CATEGORIES:
            button = QPushButton(name, objectName="chip")
            button.clicked.connect(lambda _=False, n=name: shell.open_menu(category=n))
            chips.addWidget(button)
        chips.addStretch()
        layout.addLayout(chips)

        layout.addWidget(make_label("⭐ Best Sellers", "section"))
        self.best_grid = ItemGrid(columns=2)
        self.best_grid.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.best_grid.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.best_grid.add_clicked.connect(shell.add_to_cart)
        layout.addWidget(self.best_grid)

        header = QHBoxLayout()
        header.addWidget(make_label("Popular for lunch", "section"))
        header.addStretch()
        view = QPushButton("View menu", objectName="ghost")
        view.clicked.connect(lambda: shell.open_menu())
        header.addWidget(view)
        layout.addLayout(header)

        self.grid = ItemGrid(columns=2)
        self.grid.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.grid.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.grid.add_clicked.connect(shell.add_to_cart)
        layout.addWidget(self.grid)

    def refresh(self):
        name = self.shell.user["name"].split()[0].capitalize()
        self.greeting.setText(f"Good day, {name}!")
        self.banner_text.setText(f"Time to recharge, {name}!")
        self.best_grid.show_items(self.shell.db.list_items(best_seller_only=True))
        self.grid.show_items(self.shell.db.list_items(popular_only=True))
        for grid in (self.best_grid, self.grid):  # as tall as its cards; the page itself scrolls
            grid.setFixedHeight(grid.holder.sizeHint().height() + 4)


class MenuPage(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        layout = page_layout(self)
        layout.addWidget(make_label("Our Menu", "title"))

        self.search = QLineEdit(placeholderText="🔍  Search by name, category or description")
        self.search.textChanged.connect(self.refresh)
        layout.addWidget(self.search)

        self.chips = ChipBar(["All"] + CATEGORIES)
        self.chips.changed.connect(lambda _: self.refresh())
        layout.addWidget(self.chips)

        self.grid = ItemGrid(columns=2)
        self.grid.add_clicked.connect(shell.add_to_cart)
        layout.addWidget(self.grid, 1)

    def set_filters(self, category=None, keyword=None):
        if category is not None:
            self.chips.select(category, emit=False)
        if keyword is not None:
            self.search.blockSignals(True)
            self.search.setText(keyword)
            self.search.blockSignals(False)

    def refresh(self):
        self.grid.show_items(self.shell.db.list_items(
            category=self.chips.current, keyword=self.search.text()))


class CartPage(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        layout = page_layout(self)
        layout.addWidget(make_label("Checkout", "title"))
        layout.addWidget(make_label("My Cart", "section"))

        scroll = QScrollArea(widgetResizable=True)
        holder = QWidget()
        self.rows = QVBoxLayout(holder)
        self.rows.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(holder)
        layout.addWidget(scroll, 1)

        self.total_label = make_label("", "section")
        layout.addWidget(self.total_label)
        self.pickup_label = make_label("", "muted")
        layout.addWidget(self.pickup_label)

        pay_row = QHBoxLayout()
        pay_row.addWidget(make_label("Payment method:", "section"))
        self.payment = QComboBox()
        self.payment.addItems(CHECKOUT_METHODS)
        self.payment.setCurrentText(DEFAULT_PAYMENT)
        pay_row.addWidget(self.payment, 1)
        layout.addLayout(pay_row)

        buttons = QHBoxLayout()
        self.clear_button = QPushButton("Clear cart", objectName="ghost")
        self.clear_button.clicked.connect(self.clear_cart)
        self.place_button = QPushButton("Place Order  →")
        self.place_button.clicked.connect(self.place_order)
        buttons.addWidget(self.clear_button)
        buttons.addWidget(self.place_button, 1)
        layout.addLayout(buttons)

    def refresh(self):
        cart = self.shell.cart
        clear_layout(self.rows)
        if not cart:
            empty = make_label("Your cart is empty.\nOpen the Menu and add something tasty!", "muted")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.rows.addWidget(empty)
        for item_id, qty in cart.items():
            item = self.shell.db.get_item(item_id)
            self.rows.addWidget(self._row(item, qty))
        self.total_label.setText(f"Total: {money(self.shell.cart_total())}")
        self.pickup_label.setText(f"Pickup point: {self.shell.user['pickup']}")
        self.place_button.setEnabled(bool(cart))
        self.clear_button.setEnabled(bool(cart))

    def _row(self, item, qty):
        card = QFrame(objectName="card")
        row = QHBoxLayout(card)
        row.addWidget(make_label(item["name"]), 1)
        row.addWidget(make_label(money(item["price"]), "price"))
        minus = QPushButton("−", objectName="qty")
        plus = QPushButton("+", objectName="qty")
        minus.clicked.connect(lambda: self.shell.change_qty(item["id"], -1))
        plus.clicked.connect(lambda: self.shell.change_qty(item["id"], +1))
        row.addWidget(minus)
        row.addWidget(make_label(str(qty)))
        row.addWidget(plus)
        row.addWidget(make_label(money(item["price"] * qty), "price"))
        remove = QPushButton("Remove", objectName="danger")
        remove.clicked.connect(lambda: self.shell.remove_from_cart(item["id"]))
        row.addWidget(remove)
        return card

    def clear_cart(self):
        self.shell.cart.clear()
        self.shell.cart_changed()
        self.shell.toast.show_message("Your cart is now empty.")

    def place_order(self):
        method = self.payment.currentText()
        # The payment dialog also works as the "are you sure?" confirmation.
        dialog = PaymentDialog(method, self.shell.cart_total(), self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            self.shell.toast.show_message("Order not placed. Your cart has been kept.")
            return
        try:
            order = self.shell.db.place_order(self.shell.user["id"], self.shell.cart,
                                             dialog.chosen_method())
        except ValidationError as error:
            QMessageBox.warning(self, "Cannot place order", str(error))
            return
        except sqlite3.Error:
            self.shell.db.conn.rollback()
            QMessageBox.critical(self, "Database error",
                                 "Your order was not saved. Your cart has been kept; please try again.")
            return
        try:
            save_receipt(order)
        except ReceiptError as error:
            QMessageBox.warning(self, "Receipt not saved", f"Your order was placed. {error}")
        self.shell.cart.clear()
        self.shell.cart_changed()
        OrderPlacedDialog(order, self).exec()
        self.shell.go("orders")


class PaymentDialog(QDialog):
    """Confirm the order and 'pay'. Online payments are simulated (no real charge)."""

    def __init__(self, method, total, parent=None):
        super().__init__(parent)
        self.method = method
        self.setWindowTitle("Confirm order")
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        layout.addWidget(make_label(method, "title"))
        layout.addWidget(make_label(f"Amount to pay: {money(total)}", "section"))
        self.wallet_number = self.channel = None
        if method == "Online Payment":
            self.channel = QComboBox()
            self.channel.addItems(ONLINE_CHANNELS)
            layout.addWidget(self.channel)
            self.wallet_number = QLineEdit()
            layout.addWidget(self.wallet_number)
            self.channel.currentTextChanged.connect(self.show_channel)
            self.show_channel(self.channel.currentText())
        if method == "Pay at the Counter":
            layout.addWidget(make_label(
                f"Show your order number at the counter and pay {money(total)} there when you pick up your order.", "muted", wrap=True))
        else:
            layout.addWidget(make_label(
                "Prototype: this payment is simulated and no real money is charged.", "muted", wrap=True))
        self.error = make_label("", "error")
        layout.addWidget(self.error)
        buttons = QHBoxLayout()
        cancel = QPushButton("Cancel", objectName="ghost")
        cancel.clicked.connect(self.reject)
        self.confirm = QPushButton("Confirm order" if method == "Pay at the Counter" else "Pay now")
        self.confirm.clicked.connect(self.pay)
        buttons.addWidget(cancel)
        buttons.addWidget(self.confirm, 1)
        layout.addLayout(buttons)

    def show_channel(self, channel):
        """Only GCash and Maya need a mobile number."""
        self.wallet_number.setVisible(channel in WALLETS)
        self.wallet_number.setPlaceholderText(f"{channel} number, e.g. 09171234567")

    def chosen_method(self):
        """What is saved with the order: the online channel, or Pay at the Counter."""
        return self.channel.currentText() if self.channel else self.method

    def pay(self):
        try:
            if self.channel and self.channel.currentText() in WALLETS:
                validate_wallet_number(self.wallet_number.text(), self.channel.currentText())
        except ValidationError as error:
            self.error.setText(str(error))
            return
        self.accept()


class OrderPlacedDialog(QDialog):
    def __init__(self, order, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Order Placed")
        layout = QVBoxLayout(self)
        check = make_label("✔", "tagOk")
        check.setStyleSheet("font-size:36px;")
        check.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(check)
        layout.addWidget(make_label("Order Placed!", "title"), 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(make_label("Your order has been successfully placed."), 0,
                         Qt.AlignmentFlag.AlignCenter)
        ref = make_label(order["ref"], "title")
        layout.addWidget(ref, 0, Qt.AlignmentFlag.AlignCenter)
        wait = (parse_dt(order["ready_at"]) - parse_dt(order["placed_at"])).seconds
        layout.addWidget(make_label(f"Total: {money(order['total'])}"))
        layout.addWidget(make_label(f"Pickup point: {order['pickup']}"))
        layout.addWidget(make_label(f"Payment: {order['payment_method']} ({order['payment_status']})"))
        layout.addWidget(make_label(f"Estimated prep time: about {friendly_wait(wait)}"))
        ok = QPushButton("View My Orders")
        ok.clicked.connect(self.accept)
        layout.addWidget(ok)


def friendly_wait(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 60} min {seconds % 60:02d} sec" if seconds >= 60 else f"{seconds} sec"


class OrderDetailsDialog(QDialog):
    def __init__(self, order, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Order Details")
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        layout.addWidget(make_label(order["ref"], "title"))
        placed = parse_dt(order["placed_at"])
        layout.addWidget(make_label(f"Placed: {placed:%b %d, %Y  %I:%M %p}"))
        layout.addWidget(make_label(f"Pickup point: {order['pickup']}"))
        for item in order["items"]:
            layout.addWidget(make_label(
                f"{item['name']} × {item['qty']}      {money(item['price'] * item['qty'])}"))
        layout.addWidget(make_label(f"Total: {money(order['total'])}", "section"))
        layout.addWidget(make_label(
            f"Payment: {order['payment_method']} ({order['payment_status']})"))
        if order["status"] == "Preparing":
            remaining = (parse_dt(order["ready_at"]) - datetime.now()).total_seconds()
            layout.addWidget(make_label("Order Status: Preparing your order", "tagPrep"))
            layout.addWidget(make_label(
                f"Ready in about {friendly_wait(remaining)}. We'll notify you when it's done."))
        elif order["status"] == "Cancelled":
            layout.addWidget(make_label("Order Status: Order Cancelled", "tagOut"))
        else:
            layout.addWidget(make_label("Order Status: Order Completed", "tagOk"))
            layout.addWidget(make_label(
                f"Show {order['ref']} at the {order['pickup']} to claim your food."))
        receipt = QPushButton("View receipt")
        receipt.clicked.connect(lambda: self.show_receipt(order))
        layout.addWidget(receipt)
        close = QPushButton("Close", objectName="ghost")
        close.clicked.connect(self.accept)
        layout.addWidget(close)

    def show_receipt(self, order):
        try:
            text = open_receipt(order)
        except ReceiptError as error:
            QMessageBox.warning(self, "Receipt", str(error))
            return
        QMessageBox.information(self, "Receipt", text)


class OrdersPage(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        layout = page_layout(self)
        layout.addWidget(make_label("My Orders", "title"))
        self.chips = ChipBar(["All", "Preparing", "Completed", "Cancelled"])
        self.chips.changed.connect(lambda _: self.refresh())
        layout.addWidget(self.chips)

        scroll = QScrollArea(widgetResizable=True)
        holder = QWidget()
        self.rows = QVBoxLayout(holder)
        self.rows.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(holder)
        layout.addWidget(scroll, 1)

    def cancel_order(self, order):
        """Ask the customer to confirm, then cancel an order that is still Preparing."""
        answer = QMessageBox.question(
            self, "Cancel order",
            f"Cancel order {order['ref']} ({money(order['total'])})?\nThis cannot be undone.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            cancelled = self.shell.db.cancel_order(order["id"], self.shell.user["id"])
        except ValidationError as error:
            QMessageBox.warning(self, "Cannot cancel", str(error))
        except sqlite3.Error:
            self.shell.db.conn.rollback()
            QMessageBox.critical(self, "Database error", "The order was not cancelled. Please try again.")
        else:
            try:
                save_receipt(cancelled)  # update the file to show Cancelled / Refunded
            except ReceiptError as error:
                QMessageBox.warning(self, "Receipt not updated", str(error))
            note = " Your payment will be refunded." if cancelled["payment_status"] == "Refunded" else ""
            self.shell.toast.show_message(f"Order {cancelled['ref']} was cancelled.{note}", 5000)
        self.refresh()

    def refresh(self):
        clear_layout(self.rows)
        orders = self.shell.db.list_orders(self.shell.user["id"], self.chips.current)
        if not orders:
            self.rows.addWidget(make_label("No orders to show here yet.", "muted"))
        for order in orders:
            self.rows.addWidget(self._card(order))

    def _card(self, order):
        card = QFrame(objectName="card")
        row = QHBoxLayout(card)
        info = QVBoxLayout()
        title = order["items"][0]["name"]
        if len(order["items"]) > 1:
            title += f" +{len(order['items']) - 1} more"
        info.addWidget(make_label(title))
        count = sum(i["qty"] for i in order["items"])
        placed = parse_dt(order["placed_at"])
        info.addWidget(make_label(
            f"{order['ref']} | {count} item{'s' if count != 1 else ''} | {placed:%b %d, %Y}", "muted"))
        info.addWidget(make_label(f"Total: {money(order['total'])}", "price"))
        row.addLayout(info, 1)
        status = order["status"]
        tag = {"Completed": "tagOk", "Preparing": "tagPrep", "Cancelled": "tagOut"}[status]
        row.addWidget(make_label(status, tag))
        details = QPushButton("View details", objectName="ghost")
        details.clicked.connect(lambda: OrderDetailsDialog(order, self).exec())
        row.addWidget(details)
        if status == "Preparing":  # a customer can still change their mind
            cancel = QPushButton("Cancel order", objectName="danger")
            cancel.clicked.connect(lambda: self.cancel_order(order))
            row.addWidget(cancel)
        return card


class AccountPage(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        layout = page_layout(self)
        layout.addWidget(make_label("Account", "title"))
        self.name = make_label("", "section")
        self.email = make_label("", "muted")
        self.sid = make_label("", "muted")
        for widget in (self.name, self.email, self.sid):
            layout.addWidget(widget)

        edit = QPushButton("Edit name", objectName="ghost")
        edit.clicked.connect(self.edit_name)
        layout.addWidget(edit, 0, Qt.AlignmentFlag.AlignLeft)

        layout.addWidget(make_label("Pickup information", "section"))
        self.pickup = QComboBox()
        self.pickup.addItems(PICKUP_POINTS)
        self.pickup.activated.connect(self.save_pickup)
        layout.addWidget(self.pickup)

        layout.addWidget(make_label("Notifications", "section"))
        self.notify = QCheckBox("Alert me when my order is ready to claim")
        self.notify.clicked.connect(self.save_notify)
        layout.addWidget(self.notify)

        layout.addWidget(make_label("Help & Support", "section"))
        layout.addWidget(make_label(
            "1. Browse the Menu or use Search to find your food.\n"
            "2. Tap Add to put an item in your cart (max 10 each).\n"
            "3. Open the Cart, review your total, then Place Order.\n"
            "4. Track it under Orders and claim it at the canteen.\n"
            "Items tagged Sold Out cannot be ordered right now.", "muted", wrap=True))
        layout.addStretch()
        logout = QPushButton("Log out", objectName="danger")
        logout.clicked.connect(shell.logout_requested)
        layout.addWidget(logout)

    def refresh(self):
        user = self.shell.user
        self.name.setText(user["name"].title())
        self.email.setText(user["email"])
        self.sid.setText(f"Student ID: {user['student_id']}")
        self.pickup.setCurrentText(user["pickup"])
        self.notify.setChecked(bool(user["notifications"]))

    def edit_name(self):
        text, ok = QInputDialog.getText(self, "Edit name", "New name:",
                                        text=self.shell.user["name"])
        if not ok:
            return
        try:
            self.shell.db.update_name(self.shell.user["id"], text)
        except ValidationError as error:
            QMessageBox.warning(self, "Invalid name", str(error))
            return
        self.shell.reload_user()
        self.shell.toast.show_message("Name updated.")

    def save_pickup(self):
        self.shell.db.set_pickup(self.shell.user["id"], self.pickup.currentText())
        self.shell.reload_user()
        self.shell.toast.show_message(f"Pickup point set to {self.pickup.currentText()}.")

    def save_notify(self):
        self.shell.db.set_notifications(self.shell.user["id"], self.notify.isChecked())
        self.shell.reload_user()
        self.shell.toast.show_message("Notifications are now " + ("ON." if self.notify.isChecked() else "OFF."))


class StudentShell(QWidget):
    """Top bar + pages + bottom navigation. Owns the cart and the 'order ready' timer."""
    logout_requested = pyqtSignal()

    TABS = [("home", "🏠 Home"), ("menu", "🍽 Menu"), ("orders", "🧾 Orders"), ("account", "👤 Account")]

    def __init__(self, db, user):
        super().__init__()
        self.setObjectName("root")
        self.db, self.user, self.cart = db, user, {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        topbar = QWidget(objectName="topbar")
        # One grid cell holds both, so the logo stays in the exact centre of the bar.
        top = QGridLayout(topbar)
        logo_row = QHBoxLayout()
        logo_row.addWidget(seal_label(42))
        brand = QVBoxLayout()
        brand.setSpacing(0)
        brand.addWidget(make_label("QuickBite", "brand"))
        brand.addWidget(make_label("UM CAMPUS CANTEEN", "brandSub"))
        logo_row.addLayout(brand)
        top.addLayout(logo_row, 0, 0, Qt.AlignmentFlag.AlignCenter)
        self.cart_button = QPushButton("🛒 Cart (0)", objectName="ghost")
        self.cart_button.clicked.connect(lambda: self.go("cart"))
        top.addWidget(self.cart_button, 0, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        outer.addWidget(topbar)

        self.pages = {"home": HomePage(self), "menu": MenuPage(self), "cart": CartPage(self),
                      "orders": OrdersPage(self), "account": AccountPage(self)}
        self.stack = QStackedWidget()
        for page in self.pages.values():
            self.stack.addWidget(page)
        outer.addWidget(self.stack, 1)

        nav = QHBoxLayout()
        nav.setSpacing(0)
        self.nav_buttons = {}
        for key, label in self.TABS:
            button = QPushButton(label, objectName="nav")
            button.setCheckable(True)
            button.clicked.connect(lambda _=False, k=key: self.go(k))
            nav.addWidget(button)
            self.nav_buttons[key] = button
        outer.addLayout(nav)

        self.toast = Toast(self)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_notifications)
        self.timer.start(1000)
        self.go("home")

    # ----- navigation -----
    def go(self, key):
        page = self.pages[key]
        self.stack.setCurrentWidget(page)
        for name, button in self.nav_buttons.items():
            button.setChecked(name == key)
        page.refresh()

    def open_menu(self, category="All", keyword=""):
        self.pages["menu"].set_filters(category, keyword)
        self.go("menu")

    def reload_user(self):
        self.user = self.db.get_user(self.user["id"])
        self.pages["account"].refresh()

    # ----- cart -----
    def cart_total(self):
        return sum(self.db.get_item(i)["price"] * q for i, q in self.cart.items())

    def cart_changed(self):
        count = sum(self.cart.values())
        self.cart_button.setText(f"🛒 Cart ({count})")
        if self.stack.currentWidget() is self.pages["cart"]:
            self.pages["cart"].refresh()

    def add_to_cart(self, item_id):
        item = self.db.get_item(item_id)
        if not item["available"]:
            self.toast.show_message(f"Sorry, {item['name']} is currently Sold Out!")
            return
        have = self.cart.get(item_id, 0)
        if have + 1 > MAX_QTY:
            self.toast.show_message(f"You can order at most {MAX_QTY} of one item.")
            return
        self.cart[item_id] = have + 1
        self.cart_changed()
        self.toast.show_message(f"Added 1 × {item['name']} to your cart.", 1800)

    def change_qty(self, item_id, delta):
        new_qty = self.cart.get(item_id, 0) + delta
        if new_qty <= 0:
            self.remove_from_cart(item_id)
        elif new_qty > MAX_QTY:
            self.toast.show_message(f"You can order at most {MAX_QTY} of one item.")
        else:
            self.cart[item_id] = new_qty
            self.cart_changed()

    def remove_from_cart(self, item_id):
        name = self.db.get_item(item_id)["name"]
        self.cart.pop(item_id, None)
        self.cart_changed()
        self.toast.show_message(f"Removed {name} from your cart.", 1800)

    # ----- ready notifications -----
    def check_notifications(self):
        ready = self.db.pop_ready_notifications(self.user["id"])
        if not ready:
            return
        if self.stack.currentWidget() is self.pages["orders"]:
            self.pages["orders"].refresh()
        if self.user["notifications"]:
            order = ready[0]
            self.toast.show_message(
                f"Order {order['ref']} is ready! Head to the {order['pickup']} to claim it.", 6000)
