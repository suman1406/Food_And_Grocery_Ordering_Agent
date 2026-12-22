# 🛒 FreshCart Voice Assistant

> **Day 7 - Murf AI Voice Agent Challenge**  
> An intelligent voice-powered grocery and food ordering system built with LiveKit Agents

![FreshCart](https://img.shields.io/badge/Voice_AI-FreshCart-10b981)
![LiveKit](https://img.shields.io/badge/LiveKit-Agents-blue)
![Murf](https://img.shields.io/badge/TTS-Murf_Falcon-orange)

---

## 🎯 Overview

**FreshCart** is a production-ready voice shopping assistant that enables users to order groceries and food through natural conversation. Simply speak what you need, and the AI handles cart management, recipe suggestions, and order tracking.

### Key Capabilities

- 🗣️ **Natural Voice Ordering** - Speak naturally to add, remove, and manage items
- 🧺 **Smart Cart Management** - Track quantities, prices, and totals in real-time
- 🍝 **Recipe Intelligence** - "Get ingredients for pasta" adds everything automatically
- 📦 **Order Tracking** - Real-time status updates from received to delivered
- 🔄 **Smart Reordering** - Easily repeat previous orders
- 🔍 **Product Discovery** - Search by name, category, or dietary preferences

---

## 🚀 Quick Start

### Prerequisites

- **LiveKit Server** (installed and in PATH)
- **Python 3.12+** with `uv` package manager
- **Node.js 18+** with `pnpm`

### Installation

1. **Start LiveKit Server**
   ```bash
   livekit-server --dev --bind 127.0.0.1 --port 7880
   ```

2. **Start Backend Agent**
   ```bash
   cd backend
   uv run python src/agent.py dev
   ```

3. **Start Frontend**
   ```bash
   cd frontend
   pnpm install  # First time only
   pnpm dev
   ```

4. **Access Application**
   - Navigate to `http://localhost:3000`
   - Click "Start Shopping"
   - Grant microphone access
   - Start shopping with your voice!

---

## 💬 Example Conversations

### Basic Shopping
```
You: "Hi, I need some groceries"
FreshCart: "Welcome to FreshCart! What would you like to order?"

You: "Add 2 cartons of milk and a loaf of bread"
FreshCart: "Added 2 Whole Milk and 1 Whole Wheat Bread. Cart total: $12.27"
```

### Recipe-Based Shopping
```
You: "I need ingredients for a peanut butter sandwich"
FreshCart: "Great! I've added everything you need: Whole Wheat Bread, Peanut Butter. 
Your cart total is now $10.98"
```

### Smart Search
```
You: "Show me vegan snacks"
FreshCart: "Found 5 products: Granola Bars, Hummus, Brown Rice, Bananas, Apples..."

You: "Add the hummus and granola bars"
FreshCart: "Added 1 Hummus and 1 Granola Bars. Cart total: $9.98"
```

### Order Management
```
You: "Place my order, name is John Doe, address is 123 Main St"
FreshCart: "Perfect! Your order #ORD20251128143045 has been placed!
Total: $32.45. Status: Order received and being processed."

You: "Where is my order?"
FreshCart: "Order #ORD20251128143045 - Your order is being prepared. Total: $32.45"
```

---

## 🏗️ Architecture

### Backend (Python + LiveKit Agents)

**12 Functional Tools:**
- `add_to_cart` - Add items with quantities
- `remove_from_cart` - Remove specific items
- `update_quantity` - Modify item quantities
- `view_cart` - Display cart contents and total
- `clear_cart` - Empty the cart
- `search_products` - Search by name, category, or tags
- `add_ingredients_for_recipe` - Bundle recipe ingredients
- `place_order` - Finalize and save order
- `get_order_status` - Check order status  
- `view_order_history` - Browse past orders
- `reorder_previous` - Recreate previous orders

**Voice Pipeline:**
- **STT:** Deepgram Nova-3 (speech-to-text)
- **LLM:** Google Gemini 2.5 Flash (intelligence)
- **TTS:** Murf Falcon (voice synthesis)
- **Framework:** LiveKit Agents

### Data Layer

**catalog.json** - 25 products across 7 categories
```json
{
  "id": "001",
  "name": "Whole Wheat Bread",
  "category": "Bakery",
  "price": 3.99,
  "tags": ["whole-grain", "healthy"]
}
```

**recipes.json** - 10 recipes with ingredient mappings
```json
{
  "name": "peanut butter sandwich",
  "aliases": ["pb sandwich", "pbj"],
  "ingredients": [
    {"item_id": "001", "item_name": "Whole Wheat Bread", "quantity": 1}
  ]
}
```

**orders.json** - Persistent order history with tracking

### Frontend (Next.js + TypeScript)

- Fresh green branding (#10b981)
- Responsive voice interface
- Real-time connection status
- Modern, clean design

---

## 📦 Project Structure

```
Food_And_Grocery_Ordering_Agent/
├── backend/
│   ├── data/
│   │   ├── catalog.json       # Product catalog
│   │   ├── recipes.json        # Recipe mappings
│   │   └── orders.json         # Order history
│   ├── src/
│   │   └── agent.py           # Main agent with tools
│   ├── .env.local              # API credentials
│   └── pyproject.toml
├── frontend/
│   ├── app-config.ts           # FreshCart branding
│   └── [Next.js app files]
└── README.md
```

---

## 🛠️ Features in Detail

### Cart Management
- ✅ Add items by name with quantities
- ✅ Update quantities (set to 0 to remove)
- ✅ View itemized cart with totals
- ✅ Clear entire cart
- ✅ Real-time price calculation

### Recipe Intelligence
- ✅ 10 pre-configured recipes
- ✅ Alias support (e.g., "pbj" → peanut butter & jelly)
- ✅ Automatic multi-item bundling
- ✅ Recipes: breakfast, lunch, dinner, snacks

### Product Discovery
- ✅ Search by product name (fuzzy matching)
- ✅ Filter by category (Dairy, Snacks, etc.)
- ✅ Filter by dietary tags (vegan, gluten-free, etc.)
- ✅ Combined multi-filter support

### Order Management
- ✅ Unique order ID generation
- ✅ Timestamp tracking
- ✅ Status progression (received → delivered)
- ✅ Full order history
- ✅ Smart reordering with current prices

---

## 🔐 Configuration

Create `.env.local` in the `backend` directory:

```env
LIVEKIT_URL=ws://127.0.0.1:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
GOOGLE_API_KEY=your_google_api_key
MURF_API_KEY=your_murf_api_key
DEEPGRAM_API_KEY=your_deepgram_api_key
```

---

## 🧪 Testing

### Manual Testing Checklist

- [ ] Basic cart operations (add, remove, update)
- [ ] Recipe bundling ("ingredients for X")
- [ ] Product search with filters
- [ ] Complete order placement
- [ ] Order status checking
- [ ] Order history viewing  
- [ ] Reordering previous orders
- [ ] Cart total calculations
- [ ] Multiple item management

### Test Commands

```python
# In Python shell
from src.agent import CATALOG, RECIPES
print(f"Products: {len(CATALOG['items'])}")
print(f"Recipes: {len(RECIPES['recipes'])}")
```

---

## 📊 Metrics

- **Products:** 25 items across 7 categories
- **Recipes:** 10 meal combinations
- **Tools:** 12 functional agent tools
- **Response Time:** Sub-second cart operations
- **Voice Latency:** Optimized with preemptive generation

---

## 🎯 Use Cases

- **Quick Grocery Shopping** - "Add milk, eggs, and bread"
- **Meal Planning** - "Get ingredients for pasta for two"
- **Dietary Filtering** - "Show me all vegan items"
- **Easy Reordering** - "Order what I got last week"
- **Order Tracking** - "Where is my order?"
- **Budget Shopping** - "Keep it under $50" (coming soon)

---

## 🚧 Future Enhancements

- [ ] Budget constraint filtering
- [ ] Automated status progression
- [ ] Inventory management
- [ ] Multi-user sessions
- [ ] Payment integration (mock)
- [ ] Delivery time estimation
- [ ] Favorite items list
- [ ] Nutritional information
- [ ] Weekly meal planning

---

## 🏆 Challenge Context

**Day 7 of 10** - Murf AI Voice Agent Challenge

This project demonstrates:
- ✅ Production-ready voice commerce
- ✅ Complex state management
- ✅ Intelligent agent tools
- ✅ Natural conversation flow
- ✅ Real-world e-commerce patterns

---

## 📝 Credits

Built with:
- [LiveKit Agents](https://livekit.io/agents) - Voice AI framework
- [Murf Falcon](https://murf.ai/) - Ultra-fast TTS
- [Google Gemini](https://deepmind.google/technologies/gemini/) - LLM intelligence
- [Deepgram](https://deepgram.com/) - Speech recognition
- [Next.js](https://nextjs.org/) - Frontend framework

Part of the [Murf AI Voice Agent Challenge](https://murf.ai/)

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 🤝 Contributing

This is a challenge submission, but feel free to fork and extend!

Ideas welcome:
- Additional recipes
- More product categories
- Enhanced UI/UX
- Additional voice commands

---

## 📞 Support

For questions about this implementation:
- Review the comprehensive `walkthrough.md`
- Check conversation examples above
- Examine the `data/` JSON files for structure

---

**Built with 💚 for the Murf AI Voice Agent Challenge**

*#MurfAIVoiceAgentsChallenge #10DaysofAIVoiceAgents*

## Implementation and boundaries

agent.py exposes shopping and order tools; backend/data contains catalog, recipe and order JSON.

Demo catalog and local order storage; no live merchant payment, inventory or delivery integration. Use demo data only.
