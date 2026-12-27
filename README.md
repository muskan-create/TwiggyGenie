🌐 **Live Backend:** https://twiggygenie-zaq6.onrender.com  
📘 **API Documentation:** https://twiggygenie-zaq6.onrender.com/docs  
💚 **Health Check:** https://twiggygenie-zaq6.onrender.com/health

# 🍔 TwiggyGenie
### AI-Powered Food Ordering Assistant Using FastAPI, Gemini AI & MCP

TwiggyGenie is an AI-powered food ordering backend that allows users to discover restaurants, explore menus, manage shopping carts, preview orders, place orders and track their order status.

The backend is built using Python and FastAPI, integrates Google's Gemini AI for natural-language conversations, and provides an MCP (Model Context Protocol) server that exposes food-ordering operations as AI-accessible tools.

---

## 🚀 API Documentation

**Swagger UI – Interactive API Documentation**

http://127.0.0.1:8000/docs

**Backend Health Check**

http://127.0.0.1:8000/health

**OpenAPI JSON**

http://127.0.0.1:8000/openapi.json

> These localhost links work when the backend is running on your local machine.

---

## ✨ Key Features

### 1. Restaurant Discovery
- Search restaurants by city.
- Filter restaurants using search queries and cuisine.
- Retrieve restaurant details.
- Discover available restaurants.

### 2. Menu Management
- Retrieve restaurant menus.
- View dish names, descriptions and prices.
- Filter dishes by category.
- Support dietary and allergen preferences.
- Check dish availability.

### 3. Shopping Cart
- Add food items to the cart.
- Update item quantities.
- Remove cart items.
- View cart details.
- Calculate subtotal, delivery fee, taxes and total amount.

### 4. Order Management
- Preview orders before confirmation.
- Validate cart items.
- Place food orders.
- Generate order numbers.
- Track order status.
- Cancel eligible orders.
- Simulate order status progression.

### 5. AI Chat Integration
- Integrates Google Gemini AI.
- Understands natural-language food requests.
- Provides conversational food-ordering assistance.
- Uses food-ordering context and user preferences.
- Includes safety instructions for food-ordering interactions.

### 6. MCP Server Integration
TwiggyGenie provides an MCP server using FastMCP.

The MCP server exposes eight tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

These tools allow compatible AI clients to interact with the food-ordering backend.

### 7. Authentication & Security
- Evaluation token generation.
- JWT-based authentication.
- User-specific operations.
- Bearer token authentication.
- Password hashing.
- Protected MCP endpoints.
- Cart and order access restricted to authenticated users.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API framework |
| SQLAlchemy | Database ORM |
| SQLite | Database |
| Pydantic | Data validation |
| Gemini AI | AI-powered conversations |
| FastMCP | MCP server integration |
| JWT | Authentication |
| Uvicorn | ASGI server |
| HTTPX | HTTP client and testing |

---

## 📁 Project Structure

```text
TwiggyGenie/
│
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── ai_orchestrator.py
│   │   ├── auth.py
│   │   ├── cart_service.py
│   │   ├── chat_service.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── eval_runner.py
│   │   ├── guardrails.py
│   │   ├── intent_router.py
│   │   ├── mcp_server.py
│   │   ├── middleware.py
│   │   ├── models.py
│   │   ├── order_service.py
│   │   ├── restaurant_service.py
│   │   ├── routes.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── seed_data.py
│   │   ├── simulator.py
│   │   └── tool_service.py
│   │
│   ├── main.py
│   └── requirements.txt
│
├── .gitignore
└── README.md
```

---

## ⚙️ Installation & Setup

### Step 1: Clone Repository

```bash
git clone https://github.com/muskan-create/TwiggyGenie.git
```

### Step 2: Open Backend Folder

```bash
cd TwiggyGenie/backend
```

### Step 3: Create Virtual Environment

```bash
py -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```bash
py -m pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

Create a `.env` file inside the backend directory.

```env
APP_NAME=TwiggyGenie
DEBUG=False
DATABASE_URL=sqlite:///./twiggygenie.db
SECRET_KEY=your-secret-key
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
```

Replace the placeholder values with your own secure credentials.

Never upload `.env` or API keys to GitHub.

### Step 6: Run Backend

```bash
py -m uvicorn main:app
```

### Step 7: Open API Documentation

http://127.0.0.1:8000/docs

---

## 🔗 API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/eval/token` | Generate evaluation token |
| GET | `/api/profile` | Retrieve user profile |
| GET | `/api/auth/me` | Get authenticated user |

### Restaurants & Menus

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/restaurants` | Search restaurants |
| GET | `/api/restaurants/{id}/menu` | Retrieve restaurant menu |

### Cart

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/cart/add` | Add item to cart |
| GET | `/api/cart` | View cart |

### Orders

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/orders/preview` | Preview order |
| POST | `/api/orders/place` | Place order |
| GET | `/api/orders/{id}` | Track order |
| POST | `/api/orders/{id}/cancel` | Cancel order |

### AI Chat

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/chat` | Send natural-language messages |

### System

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check |
| GET | `/docs` | Swagger documentation |

---

## 🧠 How It Works

1. The user authenticates with the backend.
2. The backend creates a user-specific session through authentication tokens.
3. Restaurant and menu services retrieve food information.
4. Cart services manage selected dishes and calculate totals.
5. Order services validate and process order requests.
6. Gemini AI provides natural-language conversational assistance.
7. The MCP server exposes restaurant, cart and order operations as tools.
8. The order simulator updates order statuses.

---

## 🔐 Security

TwiggyGenie includes:
- JWT-based authentication.
- User-specific data access.
- Protected MCP endpoints.
- Password hashing.
- Request validation.
- Food-ordering safety guardrails.

API keys and secret credentials must be configured locally through environment variables.

---

## 👩‍💻 Developer

**Muskan Prajapati**

B.Tech – Computer Science & Engineering (Data Science)

GitHub: https://github.com/muskan-create

LinkedIn: https://www.linkedin.com/in/muskan-prajapati01/

---

## 📌 Project

TwiggyGenie – AI-Powered Food Ordering Assistant

Built with Python, FastAPI, Gemini AI and Model Context Protocol (MCP).
