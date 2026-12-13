import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path("data/ecommerce.db")

def seed_database():
    DB_PATH.parent.mkdir(parents=True,exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
        
    conn=sqlite3.Connection(DB_PATH)
    cour=conn.cursor()
    
    cour.executescript(
        """
        CREATE TABLE customers (
            customer_id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            signup_date TEXT NOT NULL
        );

        CREATE TABLE products (
            product_id TEXT PRIMARY KEY,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL,
            unit_price REAL NOT NULL,
            cost_price REAL NOT NULL
        );

        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL,
            order_status TEXT NOT NULL,
            order_date TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
        );

        CREATE TABLE order_items (
            order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            product_id TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            item_price REAL NOT NULL,
            freight_value REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders (order_id),
            FOREIGN KEY (product_id) REFERENCES products (product_id)
        );

        CREATE TABLE payments (
            payment_id TEXT PRIMARY KEY,
            order_id TEXT NOT NULL,
            payment_method TEXT NOT NULL,
            payment_amount REAL NOT NULL,
            payment_status TEXT NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders (order_id)
        );
        """
    )
    
    random.seed(42)
    
    cities=[
        ("Pune", "Maharashtra"),
        ("Nagpur", "Maharashtra"),
        ("Mumbai", "Maharashtra"),
        ("Bengaluru", "Karnataka"),
        ("Hyderabad", "Telangana"),
        ("Delhi", "Delhi"),
        ("Chennai", "Tamil Nadu"),
    ]
    
    customers=[]
    
    start_date=datetime(2026,1,1)
    for i in range(1,51):
        cid=f"CUST-{i:03d}"
        city,state=random.choice(cities)
        signup = (start_date + timedelta(days=random.randint(0, 300))).strftime("%Y-%m-%d")
        customers.append((cid, f"Customer {i}", f"customer{i}@example.com", city, state, signup))
        
    cour.executemany(
        "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)",
        customers,
    )
    
    catalog = [
        ("PROD-001", "Wireless Noise-Canceling Headphones", "Electronics", 3499.0, 2100.0),
        ("PROD-002", "Mechanical Gaming Keyboard", "Electronics", 2899.0, 1650.0),
        ("PROD-003", "Ergonomic Office Chair", "Furniture", 8999.0, 5400.0),
        ("PROD-004", "Standing Desk Converter", "Furniture", 6499.0, 3900.0),
        ("PROD-005", "Stainless Steel Insulated Bottle", "Home & Kitchen", 799.0, 350.0),
        ("PROD-006", "Pour-Over Coffee Maker", "Home & Kitchen", 1599.0, 820.0),
        ("PROD-007", "Running Shoes", "Footwear", 2499.0, 1300.0),
        ("PROD-008", "Data Analytics Handbook", "Books", 899.0, 400.0),
    ]
    
    cour.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?)", catalog)
    
    statuses = ["delivered", "delivered", "delivered", "shipped", "cancelled"]
    methods = ["UPI", "Credit Card", "Debit Card", "Net Banking"]
    
    orders = []
    order_items = []
    payments = []

    for o_idx in range(1, 161):
        oid = f"ORD-{o_idx:04d}"
        cid = random.choice(customers)[0]
        status = random.choice(statuses)
        odate = (datetime(2025, 6, 1) + timedelta(days=random.randint(0, 180))).strftime("%Y-%m-%d")
        orders.append((oid, cid, status, odate))

        num_items = random.randint(1, 3)
        chosen_products = random.sample(catalog, k=num_items)
        order_total = 0.0

        for prod in chosen_products:
            qty = random.randint(1, 3)
            price = prod[3]
            freight = round(random.uniform(49.0, 199.0), 2)
            order_items.append((oid, prod[0], qty, price, freight))
            order_total += round(qty * price + freight, 2)

        pay_status = "refunded" if status == "cancelled" else "paid"
        payments.append((f"PAY-{o_idx:04d}", oid, random.choice(methods), round(order_total, 2), pay_status))

    cour.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)", orders)
    cour.executemany(
        "INSERT INTO order_items (order_id, product_id, quantity, item_price, freight_value) VALUES (?, ?, ?, ?, ?)",
        order_items,
    )
    cour.executemany("INSERT INTO payments VALUES (?, ?, ?, ?, ?)", payments)

    conn.commit()
    conn.close()
    print(f"Database created at {DB_PATH} with {len(customers)} customers, {len(catalog)} products, and {len(orders)} orders.")


if __name__ == "__main__":
    seed_database()