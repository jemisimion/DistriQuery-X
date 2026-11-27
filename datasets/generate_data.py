from faker import Faker
import random
import csv
from datetime import date, timedelta
import os

fake = Faker("en_IN")
random.seed(42)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Dataset sizes
NUM_CUSTOMERS = 10000
NUM_PRODUCTS = 5000
NUM_SELLERS = 500
NUM_ORDERS = 50000
NUM_REVIEWS = 30000
NUM_PAYMENTS = 50000
NUM_DELIVERIES = 50000

START_DATE = date(2025, 1, 1)
END_DATE = date(2026, 11, 25)


def random_date():
    days = (END_DATE - START_DATE).days
    return START_DATE + timedelta(days=random.randint(0, days))


regions = ["North", "South", "East", "West", "Central"]

cities = [
    ("Chennai", "Tamil Nadu", "South"),
    ("Coimbatore", "Tamil Nadu", "South"),
    ("Madurai", "Tamil Nadu", "South"),
    ("Bengaluru", "Karnataka", "South"),
    ("Hyderabad", "Telangana", "South"),
    ("Mumbai", "Maharashtra", "West"),
    ("Pune", "Maharashtra", "West"),
    ("Delhi", "Delhi", "North"),
    ("Kolkata", "West Bengal", "East"),
    ("Ahmedabad", "Gujarat", "West"),
]

categories = [
    "Electronics",
    "Mobiles",
    "Laptops",
    "Home Appliances",
    "Fashion",
    "Books",
    "Sports",
    "Beauty",
    "Furniture",
    "Grocery",
]

brands = [
    "Samsung",
    "Apple",
    "Dell",
    "HP",
    "Lenovo",
    "Sony",
    "LG",
    "Nike",
    "Adidas",
    "Boat",
]


def write_csv(filename, headers, rows):
    path = os.path.join(BASE_DIR, filename)

    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)

    print(f"Created {filename}: {len(rows)} records")


# -------------------------------------------------
# CUSTOMERS
# -------------------------------------------------

customers = []

for customer_id in range(1, NUM_CUSTOMERS + 1):
    city, state, region = random.choice(cities)

    customers.append([
        customer_id,
        fake.name(),
        fake.unique.email(),
        city,
        state,
        region,
        random.choice(["Regular", "Premium", "VIP"]),
        random_date(),
    ])

write_csv(
    "customers.csv",
    [
        "customer_id",
        "customer_name",
        "email",
        "city",
        "state",
        "region",
        "customer_segment",
        "registration_date",
    ],
    customers,
)


# -------------------------------------------------
# SELLERS
# -------------------------------------------------

sellers = []

for seller_id in range(1, NUM_SELLERS + 1):
    city, state, _ = random.choice(cities)

    sellers.append([
        seller_id,
        fake.company(),
        city,
        state,
        round(random.uniform(2.5, 5.0), 2),
        random.choice(["Individual", "Business", "Enterprise"]),
    ])

write_csv(
    "sellers.csv",
    [
        "seller_id",
        "seller_name",
        "city",
        "state",
        "seller_rating",
        "seller_type",
    ],
    sellers,
)


# -------------------------------------------------
# PRODUCTS
# -------------------------------------------------

products = []

for product_id in range(1, NUM_PRODUCTS + 1):
    category = random.choice(categories)
    brand = random.choice(brands)

    products.append([
        product_id,
        f"{brand} {category} Product {product_id}",
        category,
        category + " Accessories",
        brand,
        round(random.uniform(299, 150000), 2),
        random.randint(1, NUM_SELLERS),
        round(random.uniform(2.5, 5.0), 2),
        random_date(),
    ])

write_csv(
    "products.csv",
    [
        "product_id",
        "product_name",
        "category",
        "subcategory",
        "brand",
        "price",
        "seller_id",
        "product_rating",
        "created_date",
    ],
    products,
)


# -------------------------------------------------
# INVENTORY
# -------------------------------------------------

inventory = []

for inventory_id in range(1, NUM_PRODUCTS + 1):
    inventory.append([
        inventory_id,
        inventory_id,
        random.randint(1, 100),
        random.randint(0, 1000),
        random.randint(0, 200),
        random.randint(10, 200),
        random_date(),
    ])

write_csv(
    "inventory.csv",
    [
        "inventory_id",
        "product_id",
        "warehouse_id",
        "stock_quantity",
        "reserved_quantity",
        "reorder_level",
        "last_updated",
    ],
    inventory,
)


# -------------------------------------------------
# ORDERS
# -------------------------------------------------

orders = []

for order_id in range(1, NUM_ORDERS + 1):
    customer_id = random.randint(1, NUM_CUSTOMERS)
    product_id = random.randint(1, NUM_PRODUCTS)
    quantity = random.randint(1, 5)

    product_price = products[product_id - 1][5]
    amount = round(product_price * quantity, 2)

    city, state, region = random.choice(cities)

    orders.append([
        order_id,
        customer_id,
        product_id,
        quantity,
        random_date(),
        amount,
        region,
        random.choice(["Paid", "Pending", "Failed"]),
    ])

write_csv(
    "orders.csv",
    [
        "order_id",
        "customer_id",
        "product_id",
        "quantity",
        "order_date",
        "amount",
        "region",
        "payment_status",
    ],
    orders,
)


# -------------------------------------------------
# REVIEWS
# -------------------------------------------------

reviews = []

for review_id in range(1, NUM_REVIEWS + 1):
    product_id = random.randint(1, NUM_PRODUCTS)
    customer_id = random.randint(1, NUM_CUSTOMERS)
    rating = random.randint(1, 5)

    if rating >= 4:
        sentiment = "Positive"
    elif rating == 3:
        sentiment = "Neutral"
    else:
        sentiment = "Negative"

    reviews.append([
        review_id,
        product_id,
        customer_id,
        rating,
        fake.sentence(),
        sentiment,
        random_date(),
    ])

write_csv(
    "reviews.csv",
    [
        "review_id",
        "product_id",
        "customer_id",
        "rating",
        "review_text",
        "sentiment",
        "review_date",
    ],
    reviews,
)


# -------------------------------------------------
# PAYMENTS
# -------------------------------------------------

payments = []

for payment_id in range(1, NUM_PAYMENTS + 1):
    order = orders[payment_id - 1]

    payments.append([
        payment_id,
        order[0],
        random.choice(["UPI", "Credit Card", "Debit Card", "Net Banking", "Wallet"]),
        order[5],
        order[7],
        order[4],
    ])

write_csv(
    "payments.csv",
    [
        "payment_id",
        "order_id",
        "payment_method",
        "payment_amount",
        "payment_status",
        "transaction_date",
    ],
    payments,
)


# -------------------------------------------------
# DELIVERY
# -------------------------------------------------

deliveries = []

for delivery_id in range(1, NUM_DELIVERIES + 1):
    order = orders[delivery_id - 1]

    deliveries.append([
        delivery_id,
        order[0],
        random.randint(1, 100),
        random.choice([
            "Delhivery",
            "BlueDart",
            "Ecom Express",
            "DTDC",
            "XpressBees",
        ]),
        random.choice([
            "Delivered",
            "Shipped",
            "Processing",
            "Delayed",
        ]),
        random_date(),
        random.randint(1, 10),
    ])

write_csv(
    "delivery.csv",
    [
        "delivery_id",
        "order_id",
        "warehouse_id",
        "delivery_partner",
        "delivery_status",
        "delivery_date",
        "delivery_time_days",
    ],
    deliveries,
)


print("\n====================================")
print("DistriQuery-X dataset generation complete!")
print("====================================")