# QuickBite – Problem Analysis, Flowchart and Pseudocode

## 1. Problem analysis (Inputs → Processing → Outputs)

| | Description |
|---|---|
| **Inputs** | Student ID + password; search keyword; category/status filter; item to add; quantity changes (+, −, remove); pickup point; staff item form (name, category, description, price, status, image) |
| **Processing** | Verify login (salted PBKDF2 hash) · filter menu in SQLite · block Sold Out items · cap quantity at 10 · compute cart total · place order with unique `QB-xxxxx` reference · compare current time vs `ready_at` to set Preparing / Completed |
| **Outputs** | Menu cards, cart summary and total, order confirmation, order list with status, "order ready" notification, staff tables, error messages |
| **Special cases** | Empty cart · Sold Out item · quantity > 10 · blank item name · non-numeric / zero price · wrong password · duplicate Student ID · search with no match |

## 2. Main flowchart

```mermaid
flowchart TD
    A([Start]) --> B[Show Login]
    B --> C{Valid ID and password?}
    C -- No --> B2[Show 'Incorrect Student ID or password'] --> B
    C -- Yes --> D{Role?}
    D -- Student --> E[Student Home]
    D -- Staff --> S[Staff: Menu / Orders tabs]

    E --> F{Choose action}
    F -- Browse / Search --> G[Query menu in SQLite] --> H{Any match?}
    H -- No --> H2[Show 'No items found'] --> F
    H -- Yes --> I[Show item cards] --> F
    F -- Add item --> J{Item available?}
    J -- No --> J2[Show 'Sold Out'] --> F
    J -- Yes --> K{Quantity < 10?}
    K -- No --> K2[Show 'Max 10 per item'] --> F
    K -- Yes --> L[Add 1 to cart, update total] --> F
    F -- Place order --> M{Cart empty?}
    M -- Yes --> M2[Show 'Cart is empty'] --> F
    M -- No --> N{User confirms?}
    N -- No --> F
    N -- Yes --> O[Save order + items in SQLite<br/>status = Preparing, ready_at = now + prep time]
    O --> P[Show order reference and pickup point] --> F
    F -- Timer tick every 1 s --> Q{now >= ready_at?}
    Q -- Yes --> R[Set Completed, show ready notification once] --> F
    Q -- No --> F
    F -- Log out --> B

    S --> T{Staff action}
    T -- Add / Edit item --> U{Name filled and price > 0?}
    U -- No --> U2[Show error message] --> T
    U -- Yes --> V[Save item in SQLite] --> T
    T -- Activate / Deactivate --> W[Confirm, update availability] --> T
    T -- Mark order completed --> X[Update order status] --> T
    T -- Log out --> B
```

## 3. Pseudocode

```
START
  open database; create tables; seed sample data if empty
  SHOW login
  REPEAT
      READ student_id, password
      user = authenticate(student_id, password)
      IF user is None THEN show error
  UNTIL user is not None

  IF user.role == "admin" THEN run staff screen ELSE run student screen

STUDENT SCREEN
  cart = empty dictionary {item_id: qty}
  LOOP until log out
      READ action
      IF action == search/filter:
          items = SELECT from menu WHERE name/category matches keyword
          IF items is empty THEN show "No items found" ELSE show cards
      ELSE IF action == add(item):
          IF NOT item.available THEN message "Sold Out"
          ELSE IF cart[item] + 1 > MAX_QTY (10) THEN message "Max 10 per item"
          ELSE cart[item] = cart[item] + 1
      ELSE IF action == place_order:
          IF cart is empty THEN message "Cart is empty"
          ELSE IF user confirms:
              FOR each (item, qty) IN cart: re-check available and 1 <= qty <= 10
              total = SUM(price * qty)
              INSERT order (status="Preparing", ready_at = now + PREP_SECONDS)
              clear cart; show reference QB-xxxxx
      EVERY 1 second:
          UPDATE orders SET status="Completed" WHERE ready_at <= now
          FOR each newly completed order: show "ready" notification once

STAFF SCREEN
  LOOP until log out
      IF action == add/edit item:
          IF name is blank THEN error "Item name is required."
          ELSE IF price is not a number OR price <= 0 THEN error
          ELSE save item
      IF action == activate/deactivate: confirm, then update availability
      IF action == mark completed: update order status
END
```
