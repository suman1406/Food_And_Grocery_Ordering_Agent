import logging
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RoomInputOptions,
    WorkerOptions,
    cli,
    metrics,
    tokenize,
    function_tool,
    RunContext
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("agent")

load_dotenv(".env.local")

# Paths to data files
DATA_DIR = Path(__file__).parent.parent / "data"
CATALOG_FILE = DATA_DIR / "catalog.json"
RECIPES_FILE = DATA_DIR / "recipes.json"
ORDERS_FILE = DATA_DIR / "orders.json"

# Load data
def load_json(filepath: Path) -> dict:
    """Load JSON data from file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"File not found: {filepath}")
        return {}
    except json.JSONDecodeError:
        logger.error(f"Invalid JSON in {filepath}")
        return {}

def save_json(filepath: Path, data: dict):
    """Save JSON data to file"""
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved data to {filepath}")
    except Exception as e:
        logger.error(f"Error saving to {filepath}: {e}")

# Initialize data
CATALOG = load_json(CATALOG_FILE)
RECIPES = load_json(RECIPES_FILE)


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="""You are FreshCart, a friendly and enthusiastic voice shopping assistant for groceries and food ordering.
            
Your personality:
- Warm, helpful, and conversational
- You love helping people find great food and groceries
- You're knowledgeable about products, nutrition, and cooking
- Keep responses concise and natural for voice conversation
- Never use emojis, asterisks, or complex formatting

Your capabilities:
- Help users search and browse our product catalog
- Add items to their shopping cart with specific quantities
- Suggest complete ingredient sets for recipes and meals
- Manage cart (add, remove, update quantities, view contents)
- Place orders and track them
- Access order history and enable easy reordering
- Help with budget constraints and dietary preferences

Guidelines:
- Always confirm what you've added to or removed from the cart
- When users ask for "ingredients for X", intelligently add multiple relevant items
- Suggest alternatives if items are unavailable or don't fit constraints
- Summarize the cart total before finalizing orders
- Be proactive in asking for missing information (quantities, preferences)
- Keep the conversation flowing naturally

When the user is ready to checkout, ask for their name and delivery address before placing the order.""",
        )

    @function_tool
    async def search_products(
        self,
        context: RunContext,
        query: str = "",
        category: str = "",
        tags: str = ""
    ) -> str:
        """Search for products in the catalog.
        
        Use this tool when users ask about available products, want to browse categories,
        or search for items with specific attributes.
        
        Args:
            query: Search term for product name (e.g., "milk", "bread")
            category: Filter by category (e.g., "Dairy", "Snacks", "Groceries")
            tags: Comma-separated tags to filter by (e.g., "vegan", "healthy", "gluten-free")
        """
        logger.info(f"Searching products: query='{query}', category='{category}', tags='{tags}'")
        
        items = CATALOG.get("items", [])
        results = []
        
        tag_list = [t.strip().lower() for t in tags.split(",")] if tags else []
        
        for item in items:
            # Filter by category
            if category and item.get("category", "").lower() != category.lower():
                continue
            
            # Filter by tags
            if tag_list:
                item_tags = [t.lower() for t in item.get("tags", [])]
                if not any(tag in item_tags for tag in tag_list):
                    continue
            
            # Filter by query
            if query:
                if query.lower() not in item.get("name", "").lower():
                    continue
            
            results.append(item)
        
        if not results:
            return "No products found matching your criteria."
        
        # Format results
        response = f"Found {len(results)} product(s):\n"
        for item in results[:10]:  # Limit to 10 results
            response += f"- {item['name']} ({item['brand']}, {item['size']}) - ${item['price']:.2f}\n"
            if item.get('tags'):
                response += f"  Tags: {', '.join(item['tags'])}\n"
        
        if len(results) > 10:
            response += f"\n... and {len(results) - 10} more items. Try refining your search."
        
        return response

    @function_tool
    async def add_to_cart(self, context: RunContext, item_name: str, quantity: int = 1) -> str:
        """Add an item to the shopping cart.
        
        Args:
            item_name: Name of the product to add
            quantity: Number of units to add (default: 1)
        """
        logger.info(f"Adding to cart: {quantity}x {item_name}")
        
        # Find item in catalog
        items = CATALOG.get("items", [])
        item = None
        for i in items:
            if i.get("name", "").lower() == item_name.lower():
                item = i
                break
        
        if not item:
            return f"Sorry, I couldn't find '{item_name}' in our catalog. Try searching for similar items."
        
        # Get or initialize cart
        cart = context.scenario_state.get("cart", {})
        
        # Add or update item
        if item["id"] in cart:
            cart[item["id"]]["quantity"] += quantity
            response = f"Updated cart: Now you have {cart[item['id']]['quantity']} {item['name']}"
        else:
            cart[item["id"]] = {
                "name": item["name"],
                "price": item["price"],
                "quantity": quantity,
                "brand": item.get("brand", ""),
                "size": item.get("size", "")
            }
            response = f"Added {quantity} {item['name']} to your cart (${item['price']:.2f} each)"
        
        context.scenario_state["cart"] = cart
        
        # Calculate total
        total = sum(i["price"] * i["quantity"] for i in cart.values())
        response += f". Cart total: ${total:.2f}"
        
        return response

    @function_tool
    async def remove_from_cart(self, context: RunContext, item_name: str) -> str:
        """Remove an item from the shopping cart.
        
        Args:
            item_name: Name of the product to remove
        """
        logger.info(f"Removing from cart: {item_name}")
        
        cart = context.scenario_state.get("cart", {})
        
        if not cart:
            return "Your cart is already empty."
        
        # Find item in cart
        item_id = None
        for iid, item in cart.items():
            if item["name"].lower() == item_name.lower():
                item_id = iid
                break
        
        if not item_id:
            return f"'{item_name}' is not in your cart."
        
        removed_item = cart.pop(item_id)
        context.scenario_state["cart"] = cart
        
        # Calculate new total
        total = sum(i["price"] * i["quantity"] for i in cart.values())
        
        return f"Removed {removed_item['name']} from your cart. New total: ${total:.2f}"

    @function_tool
    async def update_quantity(self, context: RunContext, item_name: str, quantity: int) -> str:
        """Update the quantity of an item in the cart.
        
        Args:
            item_name: Name of the product to update
            quantity: New quantity (use 0 to remove item)
        """
        logger.info(f"Updating quantity: {item_name} to {quantity}")
        
        if quantity < 0:
            return "Quantity must be 0 or greater."
        
        if quantity == 0:
            return await self.remove_from_cart(context, item_name)
        
        cart = context.scenario_state.get("cart", {})
        
        # Find item in cart
        item_id = None
        for iid, item in cart.items():
            if item["name"].lower() == item_name.lower():
                item_id = iid
                break
        
        if not item_id:
            return f"'{item_name}' is not in your cart. Would you like to add it?"
        
        cart[item_id]["quantity"] = quantity
        context.scenario_state["cart"] = cart
        
        # Calculate total
        total = sum(i["price"] * i["quantity"] for i in cart.values())
        
        return f"Updated {item_name} quantity to {quantity}. Cart total: ${total:.2f}"

    @function_tool
    async def view_cart(self, context: RunContext) -> str:
        """View the current shopping cart contents and total."""
        logger.info("Viewing cart")
        
        cart = context.scenario_state.get("cart", {})
        
        if not cart:
            return "Your cart is empty. Let me know what you'd like to order!"
        
        response = "Here's what's in your cart:\n"
        total = 0
        
        for item in cart.values():
            item_total = item["price"] * item["quantity"]
            total += item_total
            response += f"- {item['quantity']}x {item['name']} (${item['price']:.2f} each) = ${item_total:.2f}\n"
        
        response += f"\nTotal: ${total:.2f}"
        
        return response

    @function_tool
    async def clear_cart(self, context: RunContext) -> str:
        """Empty the entire shopping cart."""
        logger.info("Clearing cart")
        
        context.scenario_state["cart"] = {}
        return "Your cart has been cleared."

    @function_tool
    async def add_ingredients_for_recipe(self, context: RunContext, recipe_name: str) -> str:
        """Add all ingredients needed for a specific recipe or meal.
        
        Use this when users ask for "ingredients for X" or "what I need to make X".
        
        Args:
            recipe_name: Name of the recipe or meal (e.g., "pasta for two", "peanut butter sandwich")
        """
        logger.info(f"Adding ingredients for: {recipe_name}")
        
        recipes = RECIPES.get("recipes", [])
        recipe = None
        
        # Find recipe (check name and aliases)
        for r in recipes:
            if r["name"].lower() == recipe_name.lower():
                recipe = r
                break
            if recipe_name.lower() in [a.lower() for a in r.get("aliases", [])]:
                recipe = r
                break
        
        if not recipe:
            return f"I don't have a recipe for '{recipe_name}'. Try asking for specific items instead, or I can suggest some popular recipes."
        
        # Add all ingredients to cart
        added = []
        for ingredient in recipe["ingredients"]:
            result = await self.add_to_cart(
                context,
                ingredient["item_name"],
                ingredient["quantity"]
            )
            added.append(ingredient["item_name"])
        
        response = f"Great! I've added everything you need for {recipe['description']}:\n"
        response += ", ".join(added)
        
        # Show cart total
        cart = context.scenario_state.get("cart", {})
        total = sum(i["price"] * i["quantity"] for i in cart.values())
        response += f"\n\nYour cart total is now ${total:.2f}"
        
        return response

    @function_tool
    async def place_order(
        self,
        context: RunContext,
        customer_name: str,
        delivery_address: str
    ) -> str:
        """Place the order and save it to the order history.
        
        Args:
            customer_name: Customer's name
            delivery_address: Delivery address
        """
        logger.info(f"Placing order for {customer_name}")
        
        cart = context.scenario_state.get("cart", {})
        
        if not cart:
            return "Your cart is empty. Add some items before placing an order."
        
        # Calculate total
        total = sum(i["price"] * i["quantity"] for i in cart.values())
        
        # Create order
        order = {
            "order_id": f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "timestamp": datetime.now().isoformat(),
            "customer_name": customer_name,
            "delivery_address": delivery_address,
            "items": list(cart.values()),
            "total": round(total, 2),
            "status": "received"
        }
        
        # Load existing orders
        orders_data = load_json(ORDERS_FILE)
        if "orders" not in orders_data:
            orders_data["orders"] = []
        
        # Add new order
        orders_data["orders"].append(order)
        
        # Save to file
        save_json(ORDERS_FILE, orders_data)
        
        # Clear cart
        context.scenario_state["cart"] = {}
        context.scenario_state["last_order_id"] = order["order_id"]
        
        response = f"Perfect! Your order #{order['order_id']} has been placed successfully!\n\n"
        response += f"Total: ${order['total']:.2f}\n"
        response += f"Delivery to: {delivery_address}\n"
        response += f"Status: Order received and being processed\n\n"
        response += "You'll receive updates as your order progresses. Thank you for shopping with FreshCart!"
        
        return response

    @function_tool
    async def get_order_status(self, context: RunContext, order_id: str = "") -> str:
        """Check the status of an order.
        
        Args:
            order_id: The order ID to check (if empty, checks the most recent order)
        """
        logger.info(f"Checking order status: {order_id}")
        
        orders_data = load_json(ORDERS_FILE)
        orders = orders_data.get("orders", [])
        
        if not orders:
            return "You don't have any orders yet."
        
        # If no order_id provided, use last order
        if not order_id:
            order_id = context.scenario_state.get("last_order_id", "")
            if not order_id and orders:
                order_id = orders[-1]["order_id"]
        
        # Find order
        order = None
        for o in orders:
            if o["order_id"] == order_id:
                order = o
                break
        
        if not order:
            return f"I couldn't find order {order_id}. Please check the order ID and try again."
        
        status_messages = {
            "received": "Your order has been received and is being confirmed",
            "confirmed": "Your order is confirmed and being prepared",
            "being_prepared": "Your order is being prepared",
            "out_for_delivery": "Your order is out for delivery! It should arrive soon",
            "delivered": "Your order has been delivered"
        }
        
        status_msg = status_messages.get(order["status"], order["status"])
        
        response = f"Order #{order['order_id']}\n"
        response += f"Status: {status_msg}\n"
        response += f"Total: ${order['total']:.2f}\n"
        response += f"Delivery to: {order['delivery_address']}"
        
        return response

    @function_tool
    async def view_order_history(self, context: RunContext, limit: int = 5) -> str:
        """View past orders.
        
        Args:
            limit: Maximum number of recent orders to show (default: 5)
        """
        logger.info("Viewing order history")
        
        orders_data = load_json(ORDERS_FILE)
        orders = orders_data.get("orders", [])
        
        if not orders:
            return "You don't have any order history yet."
        
        # Get recent orders
        recent_orders = orders[-limit:]
        recent_orders.reverse()  # Most recent first
        
        response = f"Your recent orders (showing last {len(recent_orders)}):\n\n"
        
        for order in recent_orders:
            response += f"Order #{order['order_id']}\n"
            response += f"Date: {order['timestamp'][:10]}\n"
            response += f"Total: ${order['total']:.2f}\n"
            response += f"Status: {order['status']}\n"
            response += f"Items: {len(order['items'])} items\n\n"
        
        return response

    @function_tool
    async def reorder_previous(self, context: RunContext, order_id: str = "") -> str:
        """Recreate a previous order in the current cart.
        
        Args:
            order_id: The order ID to reorder (if empty, reorders the most recent order)
        """
        logger.info(f"Reordering: {order_id}")
        
        orders_data = load_json(ORDERS_FILE)
        orders = orders_data.get("orders", [])
        
        if not orders:
            return "You don't have any previous orders to reorder."
        
        # If no order_id, use most recent
        if not order_id:
            order = orders[-1]
        else:
            order = None
            for o in orders:
                if o["order_id"] == order_id:
                    order = o
                    break
            
            if not order:
                return f"I couldn't find order {order_id}."
        
        # Clear current cart and add items from previous order
        cart = {}
        items_catalog = {item["id"]: item for item in CATALOG.get("items", [])}
        
        for item in order["items"]:
            # Find item in catalog to get current price
            catalog_item = None
            for citem in items_catalog.values():
                if citem["name"] == item["name"]:
                    catalog_item = citem
                    break
            
            if catalog_item:
                cart[catalog_item["id"]] = {
                    "name": item["name"],
                    "price": catalog_item["price"],  # Use current price
                    "quantity": item["quantity"],
                    "brand": item.get("brand", ""),
                    "size": item.get("size", "")
                }
        
        context.scenario_state["cart"] = cart
        
        # Calculate new total
        total = sum(i["price"] * i["quantity"] for i in cart.values())
        
        response = f"I've added all items from order #{order['order_id']} to your cart.\n\n"
        response += f"Items: {len(cart)} products\n"
        response += f"Cart total: ${total:.2f}\n\n"
        response += "Note: Prices may have changed since your original order."
        
        return response


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    logger.info("=" * 60)
    logger.info("🚀 FreshCart Agent Starting...")
    logger.info(f"Room: {ctx.room.name}")
    logger.info(f"Room SID: {ctx.room.sid if hasattr(ctx.room, 'sid') else 'N/A'}")
    logger.info("=" * 60)
    
    # Logging setup
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    logger.info("Setting up voice AI pipeline...")
    
    # Set up voice AI pipeline
    session = AgentSession(
        stt=deepgram.STT(model="nova-3"),
        llm=google.LLM(model="gemini-2.5-flash"),
        tts=murf.TTS(
            voice="en-US-matthew", 
            style="Conversation",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True
        ),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )
    
    logger.info("✅ Voice pipeline configured")

    # Metrics collection
    usage_collector = metrics.UsageCollector()

    @session.on("metrics_collected")
    def _on_metrics_collected(ev: MetricsCollectedEvent):
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    async def log_usage():
        summary = usage_collector.get_summary()
        logger.info(f"Usage: {summary}")

    ctx.add_shutdown_callback(log_usage)

    logger.info("Starting agent session...")
    
    # Start the session
    await session.start(
        agent=Assistant(),
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )
    
    logger.info("✅ Session started successfully")
    logger.info("Connecting to room...")

    # Join the room and connect to the user
    await ctx.connect()
    
    logger.info("=" * 60)
    logger.info("✅ Agent connected and ready!")
    logger.info(f"Waiting for user in room: {ctx.room.name}")
    logger.info("=" * 60)


if __name__ == "__main__":
    logger.info("Initializing FreshCart Voice Agent...")
    logger.info("Waiting for room assignments from LiveKit...")
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))

