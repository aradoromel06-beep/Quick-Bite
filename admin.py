"""Canteen staff side: Menu Management (add/edit/view/activate) and Order Management."""
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QFileDialog, QGridLayout, QHBoxLayout,
                             QHeaderView, QLineEdit, QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QTabWidget, QTextEdit, QVBoxLayout, QWidget)

from dashboard import DashboardPage
from database import CATEGORIES, ValidationError, parse_dt
from widgets import item_picture, make_label, money, seal_label


def make_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    return table


def selected_id(table):
    """Return the database id stored in the selected row, or None."""
    row = table.currentRow()
    if row < 0:
        return None
    return table.item(row, 0).data(Qt.ItemDataRole.UserRole)


class ItemDialog(QDialog):
    """Add / edit a menu item. Shows 'Item name is required.' inline when invalid."""

    def __init__(self, db, item=None, parent=None):
        super().__init__(parent)
        self.db, self.item, self.image_path = db, item, (item or {}).get("image_path", "")
        self.setWindowTitle("Edit Item" if item else "Add New Item")
        self.setMinimumWidth(400)
        layout = QVBoxLayout(self)
        layout.addWidget(make_label(self.windowTitle(), "title"))

        self.name = QLineEdit(placeholderText="Item name")
        self.category = QComboBox()
        self.category.addItems(CATEGORIES)
        self.description = QTextEdit(placeholderText="Description")
        self.description.setFixedHeight(70)
        self.price = QLineEdit(placeholderText="Price (e.g. 45)")
        self.status = QComboBox()
        self.status.addItems(["Available", "Sold Out"])
        self.image_label = make_label(self.image_path or "No image selected", "muted")
        browse = QPushButton("Choose image…", objectName="ghost")
        browse.clicked.connect(self.choose_image)

        for caption, widget in (("Item name", self.name), ("Category", self.category),
                                ("Description", self.description), ("Price (₱)", self.price),
                                ("Status", self.status)):
            layout.addWidget(make_label(caption))
            layout.addWidget(widget)
        layout.addWidget(make_label("Item image"))
        layout.addWidget(browse)
        layout.addWidget(self.image_label)

        self.error = make_label("", "error")
        layout.addWidget(self.error)
        save = QPushButton("Update Item" if item else "Add Item")
        save.clicked.connect(self.save)
        layout.addWidget(save)

        if item:
            self.name.setText(item["name"])
            self.category.setCurrentText(item["category"])
            self.description.setPlainText(item["description"])
            self.price.setText(f"{item['price']:g}")
            self.status.setCurrentText("Available" if item["available"] else "Sold Out")

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose image", "",
                                              "Images (*.png *.jpg *.jpeg *.bmp)")
        if path:
            self.image_path = path
            self.image_label.setText(path)

    def save(self):
        available = self.status.currentText() == "Available"
        try:
            if self.item:
                self.db.update_item(self.item["id"], self.name.text(), self.category.currentText(),
                                    self.description.toPlainText(), self.price.text(), available,
                                    self.image_path)
            else:
                self.db.add_item(self.name.text(), self.category.currentText(),
                                 self.description.toPlainText(), self.price.text(), available,
                                 self.image_path)
        except ValidationError as error:
            self.error.setText(str(error))
            return
        self.accept()


class ItemDetailsDialog(QDialog):
    def __init__(self, item, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Item Details")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.addWidget(item_picture(item, 120), 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(make_label(item["name"], "title"))
        layout.addWidget(make_label(f"Code: {item['code']}    Category: {item['category']}"))
        layout.addWidget(make_label(item["description"] or "No description.", "muted", wrap=True))
        layout.addWidget(make_label(money(item["price"]), "price"))
        ok = item["available"]
        layout.addWidget(make_label("Active" if ok else "Inactive (Sold Out)",
                                    "tagOk" if ok else "tagOut"))
        close = QPushButton("Close", objectName="ghost")
        close.clicked.connect(self.accept)
        layout.addWidget(close)


class MenuManagement(QWidget):
    def __init__(self, db):
        super().__init__()
        self.setObjectName("page")
        self.db = db
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)

        bar = QHBoxLayout()
        self.search = QLineEdit(placeholderText="🔍  Search items")
        self.search.textChanged.connect(self.refresh)
        self.category = QComboBox()
        self.category.addItems(["All categories"] + CATEGORIES)
        self.category.currentIndexChanged.connect(self.refresh)
        self.status = QComboBox()
        self.status.addItems(["All status", "Active", "Inactive"])
        self.status.currentIndexChanged.connect(self.refresh)
        add = QPushButton("Add New Item")
        add.clicked.connect(self.add_item)
        for widget in (self.search, self.category, self.status):
            bar.addWidget(widget, 1)
        bar.addWidget(add)
        layout.addLayout(bar)

        self.table = make_table(["Code", "Name", "Category", "Price", "Status"])
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        for text, handler, name in (("View Details", self.view_item, "ghost"),
                                    ("Edit", self.edit_item, "ghost"),
                                    ("Activate / Deactivate", self.toggle_item, "good")):
            button = QPushButton(text, objectName=name)
            button.clicked.connect(handler)
            actions.addWidget(button)
        layout.addLayout(actions)
        self.empty = make_label("", "muted")
        layout.addWidget(self.empty)
        self.refresh()

    def refresh(self):
        availability = {"Active": True, "Inactive": False}.get(self.status.currentText())
        category = self.category.currentText()
        items = self.db.list_items(category=None if category.startswith("All") else category,
                                   keyword=self.search.text(), availability=availability)
        self.table.setRowCount(len(items))
        for row, item in enumerate(items):
            values = [item["code"], item["name"], item["category"], money(item["price"]),
                      "Active" if item["available"] else "Inactive"]
            for col, value in enumerate(values):
                cell = QTableWidgetItem(value)
                cell.setData(Qt.ItemDataRole.UserRole, item["id"])
                self.table.setItem(row, col, cell)
        self.empty.setText("" if items else "No items found.")

    def _selected(self):
        item_id = selected_id(self.table)
        if item_id is None:
            QMessageBox.information(self, "Select an item", "Please select an item in the list first.")
            return None
        return self.db.get_item(item_id)

    def add_item(self):
        if ItemDialog(self.db, parent=self).exec():
            self.refresh()
            QMessageBox.information(self, "Item added", "New item was successfully added.")

    def edit_item(self):
        item = self._selected()
        if item and ItemDialog(self.db, item, self).exec():
            self.refresh()
            QMessageBox.information(self, "Item updated", "Item details were successfully updated.")

    def view_item(self):
        item = self._selected()
        if item:
            ItemDetailsDialog(item, self).exec()

    def toggle_item(self):
        item = self._selected()
        if not item:
            return
        activate = not item["available"]
        verb = "activate" if activate else "deactivate"
        answer = QMessageBox.question(self, "Confirm", f"Are you sure you want to {verb} {item['name']}?")
        if answer == QMessageBox.StandardButton.Yes:
            self.db.set_item_available(item["id"], activate)
            self.refresh()
            QMessageBox.information(self, "Success", f"{item['name']} is now "
                                    + ("Active." if activate else "Inactive."))


class OrderManagement(QWidget):
    def __init__(self, db):
        super().__init__()
        self.setObjectName("page")
        self.db = db
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        bar = QHBoxLayout()
        self.status = QComboBox()
        self.status.addItems(["All", "Preparing", "Completed", "Cancelled"])
        self.status.currentIndexChanged.connect(self.refresh)
        bar.addWidget(make_label("Show orders:"))
        bar.addWidget(self.status)
        bar.addStretch()
        layout.addLayout(bar)
        self.table = make_table(["Order", "Student", "Items", "Total", "Payment", "Pickup",
                                 "Placed", "Status"])
        layout.addWidget(self.table, 1)
        done = QPushButton("Mark as Completed", objectName="good")
        done.clicked.connect(self.complete)
        layout.addWidget(done)
        self.refresh()

    def refresh(self):
        orders = self.db.list_orders(status=self.status.currentText())
        keep = selected_id(self.table)
        self.table.setRowCount(len(orders))
        for row, order in enumerate(orders):
            summary = ", ".join(f"{i['name']} ×{i['qty']}" for i in order["items"])
            values = [order["ref"], f"{order['customer']} ({order['student_no']})", summary,
                      money(order["total"]),
                      f"{order['payment_method']} ({order['payment_status']})", order["pickup"],
                      f"{parse_dt(order['placed_at']):%b %d %I:%M %p}", order["status"]]
            for col, value in enumerate(values):
                cell = QTableWidgetItem(value)
                cell.setData(Qt.ItemDataRole.UserRole, order["id"])
                self.table.setItem(row, col, cell)
            if order["id"] == keep:
                self.table.selectRow(row)

    def complete(self):
        order_id = selected_id(self.table)
        if order_id is None:
            QMessageBox.information(self, "Select an order", "Please select an order first.")
            return
        try:
            self.db.mark_order_completed(order_id)
        except ValidationError as error:
            QMessageBox.warning(self, "Cannot complete", str(error))
        self.refresh()


class AdminShell(QWidget):
    logout_requested = pyqtSignal()

    def __init__(self, db, user):
        super().__init__()
        self.setObjectName("root")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        topbar = QWidget(objectName="topbar")
        top = QGridLayout(topbar)
        logo_row = QHBoxLayout()
        logo_row.addWidget(seal_label(42))
        brand = QVBoxLayout()
        brand.setSpacing(0)
        brand.addWidget(make_label("QuickBite Staff", "brand"))
        brand.addWidget(make_label(f"Signed in as {user['name']}", "brandSub"))
        logo_row.addLayout(brand)
        top.addLayout(logo_row, 0, 0, Qt.AlignmentFlag.AlignCenter)
        logout = QPushButton("Log out", objectName="ghost")
        logout.clicked.connect(self.logout_requested)
        top.addWidget(logout, 0, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        outer.addWidget(topbar)

        self.orders = OrderManagement(db)
        self.dashboard = DashboardPage(db)
        self.tabs = QTabWidget()
        self.tabs.addTab(self.dashboard, "Dashboard")
        self.tabs.addTab(MenuManagement(db), "Menu Management")
        self.tabs.addTab(self.orders, "Orders")
        outer.addWidget(self.tabs, 1)

        # Keep the order list and dashboard live so staff see new orders and completions.
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.orders.refresh)
        self.timer.timeout.connect(self.dashboard.refresh)
        self.timer.start(3000)
