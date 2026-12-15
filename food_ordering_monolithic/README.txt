FOOD ORDERING SYSTEM - FLASK MONOLITHIC ARCHITECTURE (MONGODB)

FEATURES
1. User accounts (registration/login)
2. Restaurant listing
3. Food menu
4. Shopping cart
5. Order placement
6. Simulated online payment / Cash on Delivery
7. Order tracking
8. Delivery management (admin)

REQUIREMENTS
- Python 3.10 or newer
- MongoDB Community Server running locally, OR a MongoDB Atlas connection URI

RUN ON WINDOWS (PowerShell)
1. Extract this ZIP file and open the folder in VS Code.
2. Create a virtual environment:
   python -m venv venv
3. Activate it:
   .\venv\Scripts\Activate.ps1
4. Install dependencies:
   pip install -r requirements.txt
5. Make sure MongoDB is running.
6. Run:
   python app.py
7. Open in your browser:
   http://127.0.0.1:5000

MONGODB
- Default connection: mongodb://localhost:27017/
- Database name: food_ordering_db
- Collections: users, restaurants, menu_items, orders
- Sample restaurants and menus are inserted automatically on first run.
- Demo admin account is created automatically:
  Email: admin@food.com
  Password: admin123

MONGODB ATLAS OPTION
If using Atlas, set the MONGO_URI environment variable in PowerShell before
running the app (replace the value with your own connection string):
$env:MONGO_URI="mongodb+srv://<username>:<password>@<cluster-url>/"
python app.py

IMPORTANT
The payment option is a classroom simulation only. It does not connect to a
real payment gateway and does not charge money. Change SECRET_KEY and apply
production security settings before deployment. Do not publish your database
connection string or password.
