"""Small reusable PyQt widgets shared by the student and staff screens."""
import os

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
                             QScrollArea, QVBoxLayout, QWidget)

EMOJI = {"Meals": "🍛", "Snacks": "🍟", "Drinks": "🥤", "Desserts": "🍧"}


def money(amount):
    return f"₱{amount:,.2f}"


def make_label(text, name=None, wrap=False):
    label = QLabel(text)
    if name:
        label.setObjectName(name)
    label.setWordWrap(wrap)
    return label


def item_picture(item, size=110):
    """Return a QLabel showing the item's photo (rounded, centre-cropped), or a category emoji."""
    label = QLabel()
    label.setFixedSize(size, size)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    path = item.get("image_path") or ""
    if path and not os.path.isabs(path):  # bundled photos are stored relative to the project
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), path)
    pixmap = QPixmap(path) if path and os.path.exists(path) else QPixmap()
    if not pixmap.isNull():
        scaled = pixmap.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                               Qt.TransformationMode.SmoothTransformation)
        rounded = QPixmap(size, size)
        rounded.fill(Qt.GlobalColor.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip = QPainterPath()
        clip.addRoundedRect(0, 0, size, size, 12, 12)
        painter.setClipPath(clip)
        painter.drawPixmap((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
        painter.end()
        label.setPixmap(rounded)
    else:
        label.setObjectName("emoji")
        label.setText(EMOJI.get(item["category"], "🍽"))
    return label


def clear_layout(layout):
    while layout.count():
        child = layout.takeAt(0)
        if child.widget():
            child.widget().deleteLater()
        elif child.layout():
            clear_layout(child.layout())


class Toast(QLabel):
    """Temporary message bubble shown at the top of a parent widget."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("toast")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.hide()
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, text, ms=4000):
        self.setText(text)
        width = min(self.parentWidget().width() - 40, 460)
        self.setFixedWidth(width)
        self.adjustSize()
        self.move((self.parentWidget().width() - width) // 2, 70)
        self.raise_()
        self.show()
        self._timer.start(ms)


class ItemCard(QFrame):
    """One menu item: picture, name, description, price, availability, Add button."""
    add_clicked = pyqtSignal(int)

    def __init__(self, item):
        super().__init__()
        self.setObjectName("card")
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 12, 12, 12)
        row.addWidget(item_picture(item))

        info = QVBoxLayout()
        title = make_label(f"{item['name']}")
        title.setStyleSheet("font-weight:700; font-size:14px;")
        info.addWidget(title)
        info.addWidget(make_label(item["description"], "muted", wrap=True))
        bottom = QHBoxLayout()
        bottom.addWidget(make_label(money(item["price"]), "price"))
        available = bool(item["available"])
        bottom.addWidget(make_label("Available" if available else "Sold Out",
                                    "tagOk" if available else "tagOut"))
        if item.get("best_seller"):
            bottom.addWidget(make_label("⭐ Best Seller", "tagBest"))
        bottom.addStretch()
        info.addLayout(bottom)
        row.addLayout(info, 1)

        button = QPushButton("Add" if available else "Sold Out")
        button.setEnabled(available)
        button.clicked.connect(lambda: self.add_clicked.emit(item["id"]))
        row.addWidget(button, 0, Qt.AlignmentFlag.AlignVCenter)


class ItemGrid(QScrollArea):
    """Scrollable two-column grid of ItemCards with an empty-state message."""
    add_clicked = pyqtSignal(int)

    def __init__(self, columns=2):
        super().__init__()
        self.columns = columns
        self.setWidgetResizable(True)
        self.holder = QWidget()
        self.grid = QGridLayout(self.holder)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.grid.setSpacing(10)
        self.setWidget(self.holder)

    def show_items(self, items):
        clear_layout(self.grid)
        if not items:
            empty = make_label("No items found.", "muted")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.grid.addWidget(empty, 0, 0, 1, self.columns)
            return
        for index, item in enumerate(items):
            card = ItemCard(item)
            card.add_clicked.connect(self.add_clicked)
            self.grid.addWidget(card, index // self.columns, index % self.columns)
        for col in range(self.columns):
            self.grid.setColumnStretch(col, 1)


class ChipBar(QWidget):
    """Row of exclusive toggle buttons (category / status filters)."""
    changed = pyqtSignal(str)

    def __init__(self, names, selected=None):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.buttons = {}
        for name in names:
            button = QPushButton(name)
            button.setObjectName("chip")
            button.setCheckable(True)
            button.clicked.connect(lambda _=False, n=name: self.select(n))
            layout.addWidget(button)
            self.buttons[name] = button
        layout.addStretch()
        self.current = selected or names[0]
        self.select(self.current, emit=False)

    def select(self, name, emit=True):
        self.current = name
        for key, button in self.buttons.items():
            button.setChecked(key == name)
        if emit:
            self.changed.emit(name)


SEAL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "um_seal.png")


def seal_label(size):
    """The University of Mindanao seal, scaled to size x size (blank if the file is missing)."""
    label = QLabel()
    label.setFixedSize(size, size)
    label.setStyleSheet("background: transparent;")
    pix = QPixmap(SEAL_PATH)
    if not pix.isNull():
        label.setPixmap(pix.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation))
    return label
