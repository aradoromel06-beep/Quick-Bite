"""Order receipts saved as text files (file handling: save, read and update)."""
import os

RECEIPT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "receipts")


class ReceiptError(Exception):
    """Raised with a user-friendly message when a receipt file cannot be used."""


def receipt_path(ref, folder=None):
    return os.path.join(folder or RECEIPT_DIR, f"{ref}.txt")


def format_receipt(order):
    """Return the receipt text for one order."""
    lines = [
        "QuickBite - UM Campus Canteen",
        f"Order:    {order['ref']}",
        f"Date:     {order['placed_at']}",
        f"Student:  {order['customer']} ({order['student_no']})",
        f"Pickup:   {order['pickup']}",
        "-" * 40,
    ]
    for item in order["items"]:
        lines.append(f"{item['qty']} x {item['name']}    ₱{item['qty'] * item['price']:,.2f}")
    lines += [
        "-" * 40,
        f"Total:    ₱{order['total']:,.2f}",
        f"Payment:  {order['payment_method']} ({order['payment_status']})",
        f"Status:   {order['status']}",
    ]
    return "\n".join(lines) + "\n"


def save_receipt(order, folder=None):
    """Write (or overwrite) the receipt file and return its path."""
    path = receipt_path(order["ref"], folder)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            file.write(format_receipt(order))
    except OSError as error:
        raise ReceiptError(f"The receipt could not be saved: {error.strerror}.") from error
    return path


def read_receipt(ref, folder=None):
    """Return the text of a saved receipt."""
    try:
        with open(receipt_path(ref, folder), encoding="utf-8") as file:
            return file.read()
    except FileNotFoundError as error:
        raise ReceiptError(f"No receipt file was found for {ref}.") from error
    except (OSError, UnicodeDecodeError) as error:
        raise ReceiptError(f"The receipt for {ref} could not be read.") from error


def open_receipt(order, folder=None):
    """Return the receipt of an order, creating a missing file or updating an outdated one."""
    try:
        text = read_receipt(order["ref"], folder)
    except ReceiptError:
        text = ""
    if text != format_receipt(order):
        save_receipt(order, folder)
        text = read_receipt(order["ref"], folder)
    return text
