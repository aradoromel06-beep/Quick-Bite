"""Dark QuickBite theme with University of Mindanao red and gold accents (Qt style sheet)."""
MAROON = "#C8102E"       # UM red (accent)
MAROON_DARK = "#9E0B22"
GOLD = "#F2B705"
BG = "#0E0E0F"           # page background
PANEL = "#1A1A1C"        # cards / inputs
PANEL_2 = "#232326"
LINE = "#34343a"
TEXT = "#F2F2F2"
MUTED = "#A5A5AD"
GREEN = "#3DBE7A"
RED = "#FF5A4D"
AMBER = "#F2B705"

STYLE = f"""
* {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; color: {TEXT}; }}
QMainWindow, QWidget#page, QWidget#root {{ background: {BG}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QDialog, QMessageBox, QInputDialog {{ background: {PANEL}; }}

QLabel#brand {{ color: white; font-family: 'Impact', 'Arial Black', sans-serif; font-size: 22px;
    letter-spacing: 1px; }}
QLabel#brandSub {{ color: #f6cfd4; font-size: 11px; letter-spacing: 2px; }}
QWidget#topbar {{ background: {MAROON}; border-bottom: 3px solid {GOLD}; }}
QLabel#title {{ font-family: 'Impact', 'Arial Black', sans-serif; font-size: 24px; color: white;
    letter-spacing: 1px; }}
QLabel#section {{ font-family: 'Impact', 'Arial Black', sans-serif; font-size: 17px; letter-spacing: 1px;
    margin-top: 6px; color: white; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#error {{ color: {RED}; font-weight: 600; }}
QLabel#price {{ color: {GOLD}; font-weight: 700; font-size: 15px; }}
QLabel#tagOk {{ background: #17382a; color: {GREEN}; border-radius: 8px; padding: 2px 8px; font-weight: 600; }}
QLabel#tagOut {{ background: #3d1a18; color: {RED}; border-radius: 8px; padding: 2px 8px; font-weight: 600; }}
QLabel#tagBest {{ background: {GOLD}; color: #1a1200; border-radius: 8px; padding: 2px 8px; font-weight: 800; }}
QLabel#tagPrep {{ background: #3a2f0c; color: {AMBER}; border-radius: 8px; padding: 2px 8px; font-weight: 600; }}
QLabel#emoji {{ font-size: 40px; background: {PANEL_2}; border-radius: 10px; }}

QWidget#hero {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #8f0a1f, stop:0.55 #1b0d10, stop:1 #0E0E0F); }}
QLabel#heroTitle {{ color: white; font-family: 'Impact', 'Arial Black', sans-serif; font-size: 64px;
    letter-spacing: 2px; background: transparent; }}
QLabel#heroSub {{ color: #f1d9dc; font-size: 17px; background: transparent; }}
QLabel#heroTag {{ color: {GOLD}; font-size: 12px; font-weight: 700; letter-spacing: 3px; background: transparent; }}
QFrame#loginCard {{ background: rgba(20,20,22,235); border: 1px solid {LINE}; border-radius: 14px; }}

QFrame#card {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 12px; }}
QFrame#banner {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {MAROON}, stop:1 #1b0d10);
    border-radius: 14px; border: 1px solid {LINE}; }}
QFrame#banner QLabel {{ color: white; }}

QPushButton {{ background: {MAROON}; color: white; border: none; border-radius: 8px;
    padding: 8px 16px; font-weight: 700; }}
QPushButton:hover {{ background: #E01535; }}
QPushButton:disabled {{ background: #3a3a40; color: #8c8c94; }}
QPushButton#ghost {{ background: transparent; color: white; border: 1px solid {MAROON}; }}
QPushButton#ghost:hover {{ background: #3a1218; }}
QWidget#topbar QPushButton#ghost {{ border: 1px solid white; }}
QWidget#topbar QPushButton#ghost:hover {{ background: {MAROON_DARK}; }}
QPushButton#danger {{ background: #D63A2E; }}
QPushButton#good {{ background: #23996a; }}
QPushButton#link {{ background: transparent; color: {GOLD}; border: none; padding: 4px;
    text-decoration: underline; font-weight: 600; }}
QPushButton#link:hover {{ background: transparent; color: white; }}
QPushButton#chip {{ background: {PANEL}; color: white; border: 1px solid {LINE}; border-radius: 14px;
    padding: 5px 14px; }}
QPushButton#chip:hover {{ border: 1px solid {MAROON}; }}
QPushButton#chip:checked {{ background: {MAROON}; color: white; border: 1px solid {MAROON}; }}
QPushButton#nav {{ background: {PANEL}; color: {MUTED}; border-radius: 0; border-top: 1px solid {LINE};
    padding: 10px; font-size: 12px; }}
QPushButton#nav:checked {{ color: white; border-top: 3px solid {MAROON}; }}
QPushButton#qty {{ padding: 2px 8px; min-width: 14px; border-radius: 6px; }}

QLineEdit, QComboBox, QTextEdit, QDoubleSpinBox {{ background: {PANEL_2}; border: 1px solid {LINE};
    border-radius: 8px; padding: 7px 10px; color: white; selection-background-color: {MAROON}; }}
QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{ border: 1px solid {MAROON}; }}
QComboBox QAbstractItemView {{ background: {PANEL_2}; color: white; selection-background-color: {MAROON}; }}
QTableWidget {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 8px; gridline-color: {LINE};
    alternate-background-color: {PANEL_2}; selection-background-color: #5a1822; selection-color: white; }}
QHeaderView::section {{ background: {MAROON}; color: white; padding: 6px; border: none; font-weight: 700; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ background: {PANEL}; color: {MUTED}; padding: 10px 22px; border-top-left-radius: 8px;
    border-top-right-radius: 8px; margin-right: 3px; font-weight: 700; }}
QTabBar::tab:selected {{ background: {MAROON}; color: white; }}
QCheckBox {{ spacing: 8px; }}
QScrollBar:vertical {{ background: {BG}; width: 10px; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QLabel#toast {{ background: {MAROON}; color: white; border-radius: 10px; padding: 12px 18px; font-weight: 700; }}
"""
