# QuickBite – Functional Test Cases

Format follows Milestone 9. **All 34 automated unit tests passed (`python -m unittest -v`; run on 2026-12-14 with Python 3.12).** GUI results marked "(script)" come from a script that clicks the real PyQt6 screens using a temporary database; they were not clicked by hand.
To repeat the automated tests run `python -m unittest -v` in the project folder; for manual cases use the GUI.

Types: **N** = normal, **B** = boundary, **I** = invalid input.

## A. Automated tests (`test_database.py`)

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| LOG_001 | N | Login with correct credentials | Seed data exists | `authenticate("2026-12345","student123")` | Returns the user | Passed in unittest run | Pass |
| LOG_NEG_001 | I | Login with wrong password | Seed data exists | `authenticate("2026-12345","wrong")` | Returns `None` | Passed in unittest run | Pass |
| REG_NEG_001 | I | Register duplicate ID / bad email | Student 2026-12345 exists | Register same ID; register `not-an-email` | `ValidationError` for each; valid new account then logs in | Passed in unittest run | Pass |
| SRV_001 | N | Add a new item | Valid data | `add_item("Spaghetti","Meals","Sweet pasta","55")` | Item saved with correct name | Passed in unittest run | Pass |
| SRV_NEG_001 | I | Add item without a name | – | `add_item("   ","Meals","","55")` | `ValidationError`: "Item name is required." | Passed in unittest run | Pass |
| SRV_NEG_005 | I | Add item with bad price | – | Prices `abc`, `0`, `-5`, empty | `ValidationError` each time | Passed in unittest run | Pass |
| SRV_003 | N | Search existing item | Menu seeded | `list_items(keyword="rice")` | One or more matching items | Passed in unittest run | Pass |
| SRV_NEG_002 | I | Search non-existent item | Menu seeded | `list_items(keyword="zzzz")` | Empty list | Passed in unittest run | Pass |
| SRV_004 | N | Filter by category / status | Menu seeded | Category Drinks; availability False | Only Drinks; exactly 4 sold-out items | Passed in unittest run | Pass |
| SRV_006 | N | Activate a sold-out item | Lumpia Rice is Sold Out | `set_item_available(id, True)` | Item becomes available | Passed in unittest run | Pass |
| ORD_001 | N | Place a normal order | Logged in student | 2 × Iced Tea | Total ₱50.00, status Preparing, ref starts with `QB-` | Passed in unittest run | Pass |
| ORD_B_001 | B | Quantity boundary | Iced Tea available | Order qty 10, then qty 11 | 10 accepted; 11 raises `ValidationError` | Passed in unittest run | Pass |
| ORD_NEG_001 | I | Order a Sold Out item | Lumpia Rice Sold Out | Order 1 × Lumpia Rice | `ValidationError` | Passed in unittest run | Pass |
| ORD_NEG_002 | I | Place order with empty cart | – | `place_order(user, {})` | `ValidationError`: "Your cart is empty..." | Passed in unittest run | Pass |
| ORD_002 | N | Order completes and notifies once | `prep_seconds = 0` | Place order; call `pop_ready_notifications` twice | First call returns ≥ 1 order; second returns empty | Passed in unittest run | Pass |

## B. Manual GUI tests

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| GUI_001 | N | Student login | App running | Enter `2026-12345` / `student123`, click Log in | Student Home opens with "Good day, Romel!" | Script test (2026-12-13): Home opened with "Good day, Romel!" | Pass (script) |
| GUI_NEG_001 | I | Login fails | App running | Enter wrong password | Red message "Incorrect Student ID or password." | Script test (2026-12-13): Stayed on login page with message "Incorrect Student ID or password." | Pass (script) |
| GUI_002 | N | Add to cart | Logged in as student | Menu → click Add on Iced Tea | Toast "Added 1 × Iced Tea"; header shows Cart (1) | Script test (2026-12-13): Toast "Added 1 × Iced Tea to your cart."; header shows Cart (1) | Pass (script) |
| GUI_NEG_002 | I | Sold Out item | On Menu, Meals | Look at Lumpia Rice | Button reads "Sold Out" and is disabled | Script test (2026-12-13): Lumpia Rice button reads "Sold Out" and is disabled | Pass (script) |
| GUI_B_001 | B | Max 10 per item | Cart has 10 × Iced Tea | Click Add on Iced Tea again | Toast "You can order at most 10 of one item." | Script test (2026-12-13): Quantity stayed 10; toast "You can order at most 10 of one item." | Pass (script) |
| GUI_003 | N | Edit cart | Cart has items | Open Cart; use +, −, Remove, Clear cart | Quantities, total and badge update correctly | Script test (2026-12-13): Total and badge updated after +, −, Remove and Clear cart: 1 item(s) ₱25.00 → 2 item(s) ₱50.00 → 1 item(s) ₱25.00 → 0 item(s) ₱0.00 → 0 item(s) ₱0.00 | Pass (script) |
| GUI_004 | N | Place order | Cart has items | Cart → Place Order → Yes | "Order Placed!" dialog with ref; Orders tab shows Preparing | Script test (2026-12-13): "Confirm order" in the Pay at the Counter dialog (used instead of a Yes box); "Order Placed!" showed QB-00125; Orders tab showed Preparing | Pass (script) |
| GUI_005 | N | Order becomes ready | Order placed | Wait `QUICKBITE_PREP_SECONDS` (60 s) | Toast "Order QB-xxxxx is ready!"; status turns Completed | Script test (2026-12-13): After about 60 s toast "Order QB-00125 is ready! Head to the Main Counter to claim it."; status turned Completed | Pass (script) |
| GUI_006 | N | Notifications off | Account → untick alerts | Wait for an order to finish | No toast; order still shows Completed | Script test (2026-12-13): Alerts unticked; QB-00126 became Completed with no ready toast | Pass (script) |
| GUI_007 | N | Search in menu | Menu open | Type `tea` | Only tea items shown | Script test (2026-12-13): Shown: Iced Tea | Pass (script) |
| GUI_NEG_003 | I | Search no match | Menu open | Type `zzzz` | "No items found." | Script test (2026-12-13): "No items found." shown | Pass (script) |
| SRV_002 | N | View item details | Staff logged in (`admin`/`admin123`) | Select item → View Details | Details dialog shows correct info | Script test (2026-12-13): Dialog showed Iced Tea, D1, Drinks, ₱25.00, Active | Pass (script) |
| SRV_005 | N | Update item | Staff, item exists | Select item → Edit → change price → Update Item | Success message; list shows new price | Script test (2026-12-13): Message "Item details were successfully updated."; list shows ₱30.00 | Pass (script) |
| SRV_NEG_004 | I | Update with empty name | Staff, item exists | Edit → clear name → Update Item | "Item name is required." shown in dialog | Script test (2026-12-13): "Item name is required." shown; dialog stayed open | Pass (script) |
| SRV_006G | N | Activate / deactivate | Staff, item inactive | Select → Activate / Deactivate → Yes | Success message; Status column shows Active | Script test (2026-12-13): Message "Lumpia Rice is now Active."; Status column shows Active | Pass (script) |
| ORD_STAFF_001 | N | Staff completes order | A Preparing order exists | Orders tab → select → Mark as Completed | Status becomes Completed | Script test (2026-12-13): QB-00128 changed from Preparing to Completed | Pass (script) |
| DB_001 | N | Data persists | Order placed | Close the app and reopen | Order and menu changes still present | Script test (2026-12-09): order placed in a database file, connection closed, file reopened; the same 3 orders and order QB-00125 were still there | Pass (script) |

## C. New features: cancel order, payment, best sellers, dashboard

Automated (in `test_database.py`, all passed) unless marked GUI.

| ID | Type | Scenario | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|
| CAN_001 | N | Cancel a Preparing order | Orders → Cancel order → Yes | Status Cancelled; an online-paid order becomes Refunded, Pay at the Counter becomes Cancelled | Passed in unittest run | Pass |
| CAN_NEG_001 | I | Cancel a Completed or already-cancelled order | `cancel_order` on it | ValidationError ("already completed" / "already cancelled") | Passed in unittest run | Pass |
| CAN_NEG_002 | I | Cancel someone else's order | Other student calls `cancel_order` | ValidationError "Order not found." | Passed in unittest run | Pass |
| CAN_002 | N | Cancelled order never completes | Cancel, let ready_at pass, refresh | Status stays Cancelled; cannot be marked Completed | Passed in unittest run | Pass |
| PAY_001 | N | Payment methods | `place_order` with each | GCash, Maya, PayPal, Atome Card → Paid; Pay at the Counter → Unpaid | Passed in unittest run | Pass |
| PAY_NEG_001 | I | Unknown payment method | `place_order(..., "Bitcoin")` | ValidationError | Passed in unittest run | Pass |
| PAY_B_001 | B | GCash number length | 09171234567 (11) vs 10 and 12 digits, 08…, letters | Only 11 digits starting 09 (or +639…) accepted | Passed in unittest run | Pass |
| PAY_GUI_001 | N | Online Payment choices | Cart → Online Payment → Place Order → GCash | GCash, Maya, PayPal and Atome Card are listed; wrong number shows error; valid number accepts | Script test (2026-12-14): Cart shows Online Payment and Pay at the Counter; Online Payment lists GCash, Maya, PayPal, Atome Card; wrong GCash number shows an error, valid number is accepted (GCash, Paid) | Pass (script) |
| PAY_GUI_002 | N | Other online channels | Order with Maya, PayPal and Atome Card | Each order is Paid; only Maya asks for a number | Script test (2026-12-14): Orders placed and marked Paid with Maya, PayPal, Atome Card; only Maya asked for a number | Pass (script) |
| BST_001 | N | Two best sellers | `list_items(best_seller_only=True)` | Chicken Adobo Rice and Halo-Halo | Passed in unittest run | Pass |
| DSH_001 | N | Dashboard ignores cancelled orders | Order, check totals, cancel, check again | Sales go up, then return; Cancelled count = 1 | Passed in unittest run | Pass |
| DSH_GUI_001 | N | Dashboard screen | Staff login → Dashboard tab | Stat cards and bar charts shown | Checked with a script and screenshot | Pass |
| CAN_GUI_001 | N | Click the Cancel button and confirm | Orders tab, click Cancel order, Yes | Toast "Order ... was cancelled." | Script test (2026-12-13): Toast "Order QB-00127 was cancelled."; status Cancelled | Pass (script) |

## D. Login: Show password and Forgot password

| ID | Type | Scenario | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|
| LOG_GUI_001 | N | Show / Hide password | Type a password, click Show, then Hide | Readable after Show (button says Hide); masked again after Hide and after login | Checked with a script | Pass |
| PWD_001 | N | Forgot password | Student ID + registered e-mail + new password (twice) | New password works, old one stops working | Passed in unittest run and script | Pass |
| PWD_NEG_001 | I | Wrong e-mail / unknown ID / staff account | `reset_password` with each | ValidationError "Student ID and e-mail do not match our records."; password unchanged | Passed in unittest run | Pass |
| PWD_B_001 | B | New password length | 5 characters vs 6 characters | 5 rejected, 6 accepted | Passed in unittest run | Pass |
| PWD_NEG_002 | I | Passwords do not match | Different text in the two fields | "The two passwords do not match." | Checked with a script | Pass |

## E. Data classes: `Record`, `MenuItem`, `Order`

| ID | Type | Scenario | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|
| CLS_001 | N/B | `MenuItem` rules and read-only properties | Iced Tea qty 10 / 11; Lumpia Rice (Sold Out); assign `item.price = 1` | 10 OK; 11 and Sold Out raise `ValidationError`; assignment raises `AttributeError` | Passed in unittest run (`test_menu_item_class`) | Pass |
| CLS_002 | N | `Order` rules | GCash order (3 items) and Pay at the Counter order; cancel / complete | Paid → Refunded, Unpaid → Cancelled; a Completed order cannot be cancelled | Passed in unittest run (`test_order_class`) | Pass |
| CLS_003 | N/I | Inheritance and abstract base class | `describe()` on a `MenuItem` and an `Order`; `Record({})` | Each class returns its own text; `Record` cannot be created (`TypeError`) | Passed in unittest run (`test_polymorphic_describe_and_abstract_base`) | Pass |

## F. File handling (receipts) and error handling

Each order is saved as a text file in the `receipts/` folder (`receipts.py`): written when the order is placed, read with **View receipt**, and updated when the order changes.

| ID | Type | Scenario | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|
| RCP_001 | N | Save and read a receipt | `save_receipt`, then `read_receipt` | File holds the items and total | Passed in unittest run (`test_save_and_read`) | Pass |
| RCP_002 | N | Update after cancel | Cancel a GCash order, then open its receipt | Receipt shows Refunded and Cancelled | Passed in unittest run (`test_update_after_cancel`) | Pass |
| RCP_NEG_001 | I | Missing receipt file | Read a receipt that does not exist | Clear error; opening an order's receipt recreates it | Passed in unittest run (`test_missing_file_is_reported_then_recreated`) | Pass |
| RCP_NEG_002 | I | Damaged receipt file | Put unreadable bytes in the file | Clear error instead of a crash | Passed in unittest run (`test_damaged_receipt`) | Pass |
| RCP_NEG_003 | I | Receipt cannot be saved | Save into a path that is not a folder | `ReceiptError` | Passed in unittest run (`test_cannot_save`) | Pass |
| RCP_GUI_001 | N | Receipt on Place Order | Place an order | A `.txt` receipt is created | Script test (2026-12-14): QB-00125.txt was saved with 1 x Iced Tea, ₱25.00, Status: Preparing | Pass (script) |
| RCP_GUI_002 | N | Receipt on Cancel | Cancel the order | Receipt shows Cancelled | Script test (2026-12-14): QB-00125.txt now shows Status: Cancelled | Pass (script) |
| RCP_GUI_003 | I | View a deleted receipt | Delete the file, then View details → View receipt | Receipt is recreated and shown | Script test (2026-12-14): Deleted the file, clicked View receipt: the file was recreated and shown | Pass (script) |
| RCP_GUI_NEG_001 | I | Save fails on Place Order | Make the receipts folder unusable, place an order | Order is kept, warning shown, no crash | Script test (2026-12-14): Warning "Your order was placed. The receipt could not be saved: Cannot create a file when that file already exists."; the app kept running | Pass (script) |
| DBE_001 | I | Damaged database file | Open a file that is not a database | `sqlite3.DatabaseError` | Passed in unittest run (`test_damaged_database_raises_database_error`) | Pass |
| DBE_GUI_001 | I | Start with a damaged database | Start the app | Message is shown, no crash | Script test (2026-12-14): Damaged database file: "QuickBite cannot start" message, then the app closed without a crash | Pass (script) |

## G. Debugging log

| Problem found | How it was found | Cause | Fix | Retest |
|---|---|---|---|---|
| Searching `tea` also showed Chicken Adobo Rice, Siomai Rice and Siomai (4 pcs) | GUI_007 failed (script test, 2026-12-13) | The search matched the letters "tea" inside "steamed" in the descriptions | `list_items` now matches only at the start of a word; a check was added to `test_search_found_and_not_found` | GUI_007 showed only Iced Tea: Pass |
| A damaged database file stayed locked after the failed start | `test_damaged_database_raises_database_error` failed with `PermissionError` (2026-12-14) | `Database` did not close the connection when setup raised an error | Close the connection, then raise the error again | All 34 tests passed |
