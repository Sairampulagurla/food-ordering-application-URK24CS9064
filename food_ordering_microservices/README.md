# Food Ordering System — Microservices Architecture

This is a beginner-friendly Flask website backed by independently running services.
It implements all eight requested features:

1. User accounts — registration, login, profile lookup
2. Restaurant management — list, add, update, delete restaurants
3. Food menu — list, add, update, delete menu items
4. Shopping cart — add, view, change quantity, remove, clear
5. Order placement — create orders from the cart, view order history
6. Online payment — demo payment, payment status, payment history
7. Order tracking — view order status and tracking details
8. Delivery management — assign delivery person, update delivery status

**Payments are simulated. No real money is charged.** This is a class/demo project,
not a production payment system. Passwords are hashed. Each service owns its own
SQLite database file under its service folder.

## Architecture

Browser -> API Gateway (port 5000) -> independent Flask services:

- User Service: 5001
- Restaurant & Menu Service: 5002
- Cart Service: 5003
- Order Service: 5004
- Payment Service: 5005
- Delivery & Tracking Service: 5006

The Order Service communicates with Cart, Payment and Delivery services over HTTP.
The gateway serves the website and routes browser API requests to the right service.

## Run on Windows PowerShell

Open PowerShell in this folder:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run_all.py
```

If PowerShell blocks script activation, use:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

Keep the terminal running. Open **http://127.0.0.1:5000** in your browser.

Stop all services with Ctrl+C in the terminal.

## Run services separately

Open separate terminals (activate the same venv in each) and run:

```powershell
python services/user_service/app.py
python services/catalog_service/app.py
python services/cart_service/app.py
python services/order_service/app.py
python services/payment_service/app.py
python services/delivery_service/app.py
python gateway/app.py
```

## Main API operations

| Feature | Method | Gateway endpoint | Operation |
|---|---|---|---|
| Register | POST | `/api/users/register` | Create account |
| Login | POST | `/api/users/login` | Verify credentials |
| Restaurants | GET | `/api/restaurants` | List restaurants |
| Add restaurant | POST | `/api/restaurants` | Create restaurant |
| Update restaurant | PUT | `/api/restaurants/<id>` | Edit restaurant |
| Delete restaurant | DELETE | `/api/restaurants/<id>` | Remove restaurant |
| Menu | GET | `/api/restaurants/<id>/menu` | List food items |
| Add food | POST | `/api/restaurants/<id>/menu` | Add menu item |
| Update food | PUT | `/api/menu/<id>` | Edit food item |
| Delete food | DELETE | `/api/menu/<id>` | Remove food item |
| View cart | GET | `/api/cart/<user_id>` | Show cart |
| Add to cart | POST | `/api/cart/<user_id>/items` | Add item |
| Change quantity | PUT | `/api/cart/<user_id>/items/<item_id>` | Change quantity |
| Remove item | DELETE | `/api/cart/<user_id>/items/<item_id>` | Remove item |
| Clear cart | DELETE | `/api/cart/<user_id>` | Empty cart |
| Place order | POST | `/api/orders` | Create order from cart |
| Order history | GET | `/api/orders/user/<user_id>` | List user orders |
| Make payment | POST | `/api/payments` | Simulate payment |
| Payment status | GET | `/api/payments/order/<order_id>` | Check payment |
| Track order | GET | `/api/tracking/order/<order_id>` | Tracking details |
| Assign delivery | POST | `/api/deliveries/assign` | Assign delivery person |
| Update delivery | PUT | `/api/deliveries/<order_id>` | Change delivery status |

For the website, register/login first. The demo UI stores the signed-in user ID in
browser local storage. Restaurant/menu management endpoints can be tested using
Postman or the browser developer console.
