"""QuickBite - UM Campus Canteen Ordering System (PyQt6 + SQLite).

Run:  python main.py
Demo logins:  student 2026-12345 / student123      staff  admin / admin123
"""
import sqlite3
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QApplication, QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLineEdit, QMainWindow,
                             QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from admin import AdminShell
from database import Database, ValidationError
from styles import STYLE
from student import StudentShell
from widgets import make_label, seal_label


class PasswordField(QWidget):
    """Password box with a Show / Hide button. The QLineEdit is available as .edit"""

    def __init__(self, placeholder="Password"):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit(placeholderText=placeholder)
        self.edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.toggle = QPushButton("Show", objectName="ghost")
        self.toggle.setCheckable(True)
        self.toggle.setFixedWidth(70)
        self.toggle.clicked.connect(self.set_visible)
        row.addWidget(self.edit, 1)
        row.addWidget(self.toggle)

    def set_visible(self, visible):
        self.edit.setEchoMode(QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password)
        self.toggle.setText("Hide" if visible else "Show")
        self.toggle.setChecked(visible)


class ForgotPasswordDialog(QDialog):
    """Reset a student's password by confirming their Student ID and registered e-mail.
    Prototype: no e-mail is sent."""

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Forgot password")
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        layout.addWidget(make_label("Forgot password", "title"))
        layout.addWidget(make_label("Enter your Student ID and the e-mail you registered with, "
                                    "then choose a new password.", "muted", wrap=True))
        self.student_id = QLineEdit(placeholderText="Student ID")
        self.email = QLineEdit(placeholderText="Registered e-mail")
        self.new_password = PasswordField("New password (min 6)")
        self.confirm = PasswordField("Confirm new password")
        self.new_password.toggle.clicked.connect(self.confirm.set_visible)  # show/hide both together
        self.confirm.toggle.clicked.connect(self.new_password.set_visible)
        for widget in (self.student_id, self.email, self.new_password, self.confirm):
            layout.addWidget(widget)
        self.error = make_label("", "error")
        layout.addWidget(self.error)
        button = QPushButton("Reset password")
        button.clicked.connect(self.reset)
        layout.addWidget(button)

    def reset(self):
        if self.new_password.edit.text() != self.confirm.edit.text():
            self.error.setText("The two passwords do not match.")
            return
        try:
            self.db.reset_password(self.student_id.text(), self.email.text(),
                                   self.new_password.edit.text())
        except ValidationError as error:
            self.error.setText(str(error))
            return
        self.accept()


class RegisterDialog(QDialog):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Create account")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.addWidget(make_label("Create account", "title"))
        self.fields = {}
        for key, hint, secret in (("student_id", "Student ID", False), ("name", "Full name", False),
                                  ("email", "Email", False), ("password", "Password (min 6)", True)):
            if secret:
                field = PasswordField(hint)
                layout.addWidget(field)
                edit = field.edit
            else:
                edit = QLineEdit(placeholderText=hint)
                layout.addWidget(edit)
            self.fields[key] = edit
        self.error = make_label("", "error")
        layout.addWidget(self.error)
        button = QPushButton("Register")
        button.clicked.connect(self.register)
        layout.addWidget(button)

    def register(self):
        try:
            self.db.register_student(*(self.fields[k].text() for k in
                                       ("student_id", "name", "email", "password")))
        except ValidationError as error:
            self.error.setText(str(error))
            return
        self.accept()


class LoginPage(QWidget):
    def __init__(self, db, on_login):
        super().__init__()
        self.setObjectName("hero")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.db, self.on_login = db, on_login
        outer = QVBoxLayout(self)  # everything is centred, top to bottom
        outer.setContentsMargins(30, 20, 30, 20)
        outer.setSpacing(4)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        centre = Qt.AlignmentFlag.AlignHCenter

        seal = seal_label(140)  # the UM seal floats in the centre, above the form
        shadow = QGraphicsDropShadowEffect(seal)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 170))
        seal.setGraphicsEffect(shadow)
        outer.addWidget(seal, 0, centre)
        for text, name in (("THE UNIVERSITY OF MINDANAO · DAVAO CITY", "heroTag"),
                           ("QuickBite", "heroTitle"),
                           ("First in campus dining. Skip the line, enjoy the bite.", "heroSub")):
            label = make_label(text, name)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            outer.addWidget(label, 0, centre)
        outer.addSpacing(10)
        card = QFrame(objectName="loginCard")
        card.setFixedWidth(360)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.addWidget(make_label("Log in", "title"))
        self.student_id = QLineEdit(placeholderText="Student ID (or staff username)")
        self.password_field = PasswordField("Password")
        self.password = self.password_field.edit
        self.password.returnPressed.connect(self.login)
        self.error = make_label("", "error")
        login = QPushButton("Log in")
        login.clicked.connect(self.login)
        forgot = QPushButton("Forgot password?", objectName="link")
        forgot.clicked.connect(self.forgot_password)
        register = QPushButton("Create student account", objectName="ghost")
        register.clicked.connect(self.register)
        for widget in (self.student_id, self.password_field, self.error, login, forgot, register):
            layout.addWidget(widget)
        outer.addWidget(card, 0, centre)

    def login(self):
        user = self.db.authenticate(self.student_id.text(), self.password.text())
        if user is None:
            self.error.setText("Incorrect Student ID or password.")
            return
        self.error.setText("")
        self.password.clear()
        self.password_field.set_visible(False)  # hide the password again for the next person
        self.on_login(user)

    def forgot_password(self):
        if ForgotPasswordDialog(self.db, self).exec():
            self.error.setText("")
            QMessageBox.information(self, "Password changed",
                                    "Your password was changed. You can now log in.")

    def register(self):
        if RegisterDialog(self.db, self).exec():
            QMessageBox.information(self, "Account created", "You can now log in.")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QuickBite - UM Campus Canteen")
        self.resize(1000, 760)
        self.db = Database()
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.login_page = LoginPage(self.db, self.show_shell)
        self.stack.addWidget(self.login_page)
        self.shell = None

    def show_shell(self, user):
        shell = StudentShell(self.db, user) if user["role"] == "student" else AdminShell(self.db, user)
        shell.logout_requested.connect(self.logout)
        self.shell = shell
        self.stack.addWidget(shell)
        self.stack.setCurrentWidget(shell)

    def logout(self):
        if self.shell is not None:
            self.stack.removeWidget(self.shell)
            self.shell.timer.stop()
            self.shell.deleteLater()
            self.shell = None
        self.stack.setCurrentWidget(self.login_page)


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    try:
        window = MainWindow()
    except (sqlite3.Error, OSError) as error:
        QMessageBox.critical(None, "QuickBite cannot start",
                             f"The database file could not be opened: {error}\n"
                             "Close other programs using quickbite.db, or delete it to start fresh.")
        sys.exit(1)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
