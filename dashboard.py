"""Staff dashboard: sales numbers, order counts, top items and simple bar charts."""
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QTextOption
from PyQt6.QtWidgets import QFrame, QGridLayout, QScrollArea, QVBoxLayout, QWidget

from widgets import make_label, money

MAROON = QColor("#C8102E")
TEXT = QColor("#F2F2F2")
MUTED = QColor("#A5A5AD")


def _text(painter, rect, text, align):
    painter.drawText(rect, text, QTextOption(align))


class HBarChart(QWidget):
    """Horizontal bars: one row per (label, value)."""

    def __init__(self, fmt=str):
        super().__init__()
        self.rows, self.fmt = [], fmt
        self.setMinimumHeight(60)

    def set_data(self, rows):
        self.rows = list(rows)
        self.setMinimumHeight(max(60, len(self.rows) * 32 + 10))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.rows:
            painter.setPen(MUTED)
            _text(painter, QRectF(self.rect()), "No data yet.", Qt.AlignmentFlag.AlignCenter)
            return
        top = max(value for _, value in self.rows) or 1
        label_w, value_w, row_h = 170, 90, 32
        for i, (label, value) in enumerate(self.rows):
            y = 5 + i * row_h
            painter.setPen(TEXT)
            _text(painter, QRectF(0, y, label_w - 10, row_h - 6),
                  label, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            bar = max(2.0, (self.width() - label_w - value_w) * value / top) if value else 2.0
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(MAROON)
            painter.drawRoundedRect(QRectF(label_w, y + 3, bar, row_h - 12), 4, 4)
            painter.setPen(TEXT)
            _text(painter, QRectF(label_w + bar + 6, y, value_w, row_h - 6),
                  self.fmt(value), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)


class VBarChart(QWidget):
    """Vertical bars: one column per (label, value), used for sales per day."""

    def __init__(self, fmt=str):
        super().__init__()
        self.rows, self.fmt = [], fmt
        self.setMinimumHeight(190)

    def set_data(self, rows):
        self.rows = list(rows)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.rows:
            return
        top = max(value for _, value in self.rows) or 1
        slot = self.width() / len(self.rows)
        base = self.height() - 24            # bottom of the bars
        room = base - 22                     # tallest bar height
        for i, (label, value) in enumerate(self.rows):
            height = room * value / top if value else 0
            x = i * slot + slot * 0.2
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(MAROON if value else QColor("#34343a"))
            painter.drawRoundedRect(QRectF(x, base - max(height, 3), slot * 0.6, max(height, 3)), 4, 4)
            painter.setPen(TEXT)
            _text(painter, QRectF(i * slot, base - max(height, 3) - 20, slot, 18),
                  self.fmt(value), Qt.AlignmentFlag.AlignCenter)
            painter.setPen(MUTED)
            _text(painter, QRectF(i * slot, base + 4, slot, 18), label, Qt.AlignmentFlag.AlignCenter)


class StatCard(QFrame):
    def __init__(self, caption):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        self.value = make_label("-", "title")
        layout.addWidget(self.value)
        layout.addWidget(make_label(caption, "muted"))

    def set_value(self, text):
        self.value.setText(text)


class DashboardPage(QWidget):
    def __init__(self, db):
        super().__init__()
        self.setObjectName("page")
        self.db = db
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(widgetResizable=True)
        content = QWidget()
        content.setObjectName("page")
        scroll.setWidget(content)
        outer.addWidget(scroll)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(18, 18, 18, 18)

        layout.addWidget(make_label("Dashboard", "title"))
        grid = QGridLayout()
        self.cards = {}
        captions = [("sales", "Total sales (excl. cancelled)"), ("today", "Sales today"),
                    ("preparing", "Preparing orders"), ("completed", "Completed orders"),
                    ("cancelled", "Cancelled orders"), ("available", "Items available"),
                    ("soldout", "Items sold out"), ("customers", "Registered students")]
        for index, (key, caption) in enumerate(captions):
            self.cards[key] = StatCard(caption)
            grid.addWidget(self.cards[key], index // 4, index % 4)
        layout.addLayout(grid)

        layout.addWidget(make_label("Sales in the last 7 days", "section"))
        self.daily = VBarChart(money)
        layout.addWidget(self.daily)
        layout.addWidget(make_label("Top selling items (quantity sold)", "section"))
        self.top = HBarChart(lambda v: f"{int(v)} pc" + ("" if int(v) == 1 else "s"))
        layout.addWidget(self.top)
        layout.addWidget(make_label("Sales by payment method", "section"))
        self.payments = HBarChart(money)
        layout.addWidget(self.payments)
        layout.addStretch()
        self.refresh()

    def refresh(self):
        stats = self.db.dashboard_stats()
        by_status = stats["orders_by_status"]
        values = {"sales": money(stats["total_sales"]), "today": money(stats["sales_today"]),
                  "preparing": str(by_status["Preparing"]), "completed": str(by_status["Completed"]),
                  "cancelled": str(by_status["Cancelled"]), "available": str(stats["items_available"]),
                  "soldout": str(stats["items_sold_out"]), "customers": str(stats["customers"])}
        for key, text in values.items():
            self.cards[key].set_value(text)
        self.daily.set_data([(day[5:], total) for day, total in stats["daily_sales"]])
        self.top.set_data(stats["top_items"])
        self.payments.set_data(list(stats["sales_by_payment"].items()))
