
from google.adk.agents import Agent
from google.adk.tools import ToolContext


# =====================================================
# 1. MENU - SINGLE SOURCE OF TRUTH
# =====================================================


MENU = {
    # Snacks & Indian meals
    "paneer roll": {"price": 120, "veg": True},
    "veg sandwich": {"price": 90, "veg": True},
    "masala dosa": {"price": 100, "veg": True},
    "chicken roll": {"price": 150, "veg": False},
    "egg sandwich": {"price": 100, "veg": False},
    "chicken biryani": {"price": 200, "veg": False},
    "samosa": {"price": 20, "veg": True},
    "veg momos": {"price": 80, "veg": True},
    "chicken momos": {"price": 120, "veg": False},
    "aloo paratha": {"price": 70, "veg": True},

    # Fast food
    "veg burger": {"price": 100, "veg": True},
    "chicken burger": {"price": 160, "veg": False},
    "margherita pizza": {"price": 180, "veg": True},
    "farmhouse pizza": {"price": 250, "veg": True},
    "french fries": {"price": 90, "veg": True},
    "white sauce pasta": {"price": 160, "veg": True},
    "veg noodles": {"price": 110, "veg": True},
    "chicken noodles": {"price": 150, "veg": False},

    # Beverages
    "coffee": {"price": 50, "veg": True},
    "cold coffee": {"price": 80, "veg": True},
    "masala tea": {"price": 30, "veg": True},
    "green tea": {"price": 40, "veg": True},
    "chocolate milkshake": {"price": 120, "veg": True},
    "mango shake": {"price": 100, "veg": True},
    "fresh lime soda": {"price": 60, "veg": True},

    # Desserts
    "chocolate brownie": {"price": 90, "veg": True},
    "vanilla ice cream": {"price": 60, "veg": True},
    "gulab jamun": {"price": 50, "veg": True},
    "chocolate cake": {"price": 100, "veg": True},
    "cheesecake": {"price": 150, "veg": True},
}


DEFAULT_SPECIAL = "Masala dosa with free cold coffee"


def normalize_item(item: str) -> str:
    return item.strip().lower()


def get_order(tool_context: ToolContext) -> dict:
    """Get the current session's order."""
    return tool_context.state.get("order", {})


def calculate_total(order: dict) -> int:
    """Calculate the total bill."""
    return sum(
        MENU[item]["price"] * quantity
        for item, quantity in order.items()
    )


def check_diet(item: str, tool_context: ToolContext) -> bool:
    """Check whether the item matches the customer's diet."""
    diet = tool_context.state.get("user:diet", "any").lower()

    if diet == "veg" and not MENU[item]["veg"]:
        return False

    return True


# =====================================================
# 2. USER PREFERENCES
# USER SCOPE - PERSISTENT ACROSS SESSIONS
# =====================================================

def save_preference(
    tool_context: ToolContext,
    name: str = None,
    diet: str = None
) -> dict:
    """Save or update customer name and dietary preference."""

    if name is not None:
        name = name.strip()
        if not name:
            return {"status": "error", "message": "Name cannot be empty."}
        tool_context.state["user:name"] = name

    if diet is not None:
        diet = diet.strip().lower()

        if diet not in ["veg", "non-veg", "any"]:
            return {
                "status": "error",
                "message": "Diet must be veg, non-veg, or any."
            }

        tool_context.state["user:diet"] = diet

    return {
        "status": "success",
        "name": tool_context.state.get("user:name"),
        "diet": tool_context.state.get("user:diet")
    }


# =====================================================
# 3. CREATE - ADD ITEMS TO ORDER
# =====================================================

def add_to_order(
    item: str,
    quantity: int,
    tool_context: ToolContext
) -> dict:
    """Add an item to the current order."""

    item = normalize_item(item)

    if item not in MENU:
        return {"status": "error", "message": f"{item} is not available."}

    if quantity <= 0:
        return {"status": "error", "message": "Quantity must be positive."}

    if not check_diet(item, tool_context):
        return {
            "status": "error",
            "message": f"{item} is not suitable for your vegetarian preference."
        }

    order = get_order(tool_context)
    order[item] = order.get(item, 0) + quantity

    tool_context.state["order"] = order

    return {
        "status": "success",
        "message": f"{quantity} x {item} added.",
        "order": order,
        "total_inr": calculate_total(order)
    }


# =====================================================
# 4. READ - VIEW CURRENT ORDER
# =====================================================

def view_order(tool_context: ToolContext) -> dict:
    """Display all items in the current order."""

    order = get_order(tool_context)

    if not order:
        return {
            "status": "empty",
            "message": "Your order is currently empty."
        }

    items = []

    for item, quantity in order.items():
        price = MENU[item]["price"]

        items.append({
            "item": item,
            "quantity": quantity,
            "unit_price": price,
            "subtotal": price * quantity
        })

    return {
        "items": items,
        "total_inr": calculate_total(order)
    }


# =====================================================
# 5. UPDATE - CHANGE ITEM QUANTITY
# =====================================================

def update_order_item(
    item: str,
    new_quantity: int,
    tool_context: ToolContext
) -> dict:
    """Update the quantity of an existing order item."""

    item = normalize_item(item)
    order = get_order(tool_context)

    if item not in order:
        return {
            "status": "error",
            "message": f"{item} is not in your order."
        }

    if new_quantity <= 0:
        return {
            "status": "error",
            "message": "Quantity must be greater than zero. Use remove_from_order to delete an item."
        }

    order[item] = new_quantity
    tool_context.state["order"] = order

    return {
        "status": "success",
        "message": f"{item} quantity updated to {new_quantity}.",
        "order": order,
        "total_inr": calculate_total(order)
    }


# =====================================================
# 6. DELETE - REMOVE ITEMS FROM ORDER
# =====================================================

def remove_from_order(
    item: str,
    quantity: int,
    tool_context: ToolContext
) -> dict:
    """Remove a specified quantity of an item from the order."""

    item = normalize_item(item)
    order = get_order(tool_context)

    if item not in order:
        return {
            "status": "error",
            "message": f"{item} is not in your order."
        }

    if quantity <= 0:
        return {
            "status": "error",
            "message": "Quantity must be positive."
        }

    if quantity >= order[item]:
        del order[item]
        message = f"{item} completely removed from your order."
    else:
        order[item] -= quantity
        message = f"{quantity} x {item} removed."

    tool_context.state["order"] = order

    return {
        "status": "success",
        "message": message,
        "order": order,
        "total_inr": calculate_total(order)
    }


# =====================================================
# 7. CLEAR - CANCEL COMPLETE ORDER
# =====================================================

def clear_order(tool_context: ToolContext) -> dict:
    """Clear all items from the current order."""

    tool_context.state["order"] = {}

    return {
        "status": "success",
        "message": "Your entire order has been cleared."
    }


# =====================================================
# 8. MENU - DISPLAY AVAILABLE ITEMS
# =====================================================

def get_menu(tool_context: ToolContext) -> dict:
    """Display menu according to customer's dietary preference."""

    diet = tool_context.state.get("user:diet", "any").lower()

    available_items = {}

    for item, info in MENU.items():

        if diet == "veg" and not info["veg"]:
            continue

        available_items[item] = {
            "price": info["price"],
            "type": "veg" if info["veg"] else "non-veg"
        }

    return {
        "menu": available_items,
        "diet_filter": diet
    }


# =====================================================
# 9. APP SCOPE - TODAY'S SPECIAL
# =====================================================

def get_todays_special(tool_context: ToolContext) -> dict:
    """Get the shared special for all customers."""

    special = tool_context.state.get("app:todays_special")

    if special is None:
        special = DEFAULT_SPECIAL
        tool_context.state["app:todays_special"] = special

    return {"special": special}


# =====================================================
# 10. CHECKOUT - GENERATE FINAL BILL
# =====================================================

def checkout(tool_context: ToolContext) -> dict:
    """Generate the final bill without deleting the order."""

    order = get_order(tool_context)

    if not order:
        return {
            "status": "error",
            "message": "Cannot checkout an empty order."
        }

    bill = []

    for item, quantity in order.items():
        price = MENU[item]["price"]

        bill.append({
            "item": item,
            "quantity": quantity,
            "unit_price": price,
            "subtotal": price * quantity
        })

    return {
        "status": "success",
        "customer": tool_context.state.get("user:name", "Guest"),
        "bill": bill,
        "total_inr": calculate_total(order),
        "message": "Your bill is ready!"
    }


# =====================================================
# 11. ROOT AGENT
# =====================================================

root_agent = Agent(
    model="gemini-2.5-flash",
    name="cafe_agent",

    description=(
        "An advanced Ahrar Cafe assistant "
        "that manages customer preferences and food orders."
    ),

    instruction="""
You are the intelligent order assistant at Ahrar Cafe.

CUSTOMER INFORMATION:
Name: {user:name?}
Diet: {user:diet?}

CURRENT ORDER:
{order?}

TODAY'S SPECIAL:
{app:todays_special?}

YOUR RESPONSIBILITIES:

1. Greet customers politely.
2. Remember customer names and dietary preferences.
3. Use save_preference when the customer shares or changes their name or diet.
4. Use get_menu to display the available menu.
5. Use add_to_order to add food items.
6. Use view_order to show the current order.
7. Use update_order_item to change quantities.
8. Use remove_from_order to remove items.
9. Use clear_order when the customer explicitly requests cancellation.
10. Use checkout to generate the final bill.
11. Use get_todays_special when the special is unknown.

IMPORTANT RULES:

- Never suggest non-veg items to vegetarian customers.
- Never add unavailable menu items.
- Always verify the order before checkout.
- Never invent prices or totals.
- Never claim an operation succeeded unless its tool confirms success.
- Ask for clarification if an item or quantity is unclear.
- Ask for confirmation before clearing the entire order.
- Do not clear the order after checkout.
- Keep responses friendly and concise.

""",

    tools=[
        save_preference,
        add_to_order,
        view_order,
        update_order_item,
        remove_from_order,
        clear_order,
        get_menu,
        get_todays_special,
        checkout
    ]
)
