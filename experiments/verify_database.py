import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "user": os.getenv("POSTGRES_USER", "postgres"),
    "password": os.getenv("POSTGRES_PASSWORD"),
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", "5432")),
}

DATABASES = {
    "dq_chennai": ["customers", "orders"],
    "dq_mumbai": ["products", "sellers", "inventory"],
    "dq_delhi": ["reviews", "payments", "delivery"],
    "dq_hyderabad": [
        "regional_sales",
        "product_analytics",
        "query_execution_stats",
        "query_plan_history"
    ]
}

EXPECTED_COUNTS = {
    "dq_chennai": {
        "customers": 10000,
        "orders": 50000
    },
    "dq_mumbai": {
        "products": 5000,
        "sellers": 500,
        "inventory": 5000
    },
    "dq_delhi": {
        "reviews": 30000,
        "payments": 50000,
        "delivery": 50000
    }
}

for database, tables in DATABASES.items():

    print("\n" + "=" * 55)
    print("DATABASE:", database)
    print("=" * 55)

    connection = None

    try:
        config = DB_CONFIG.copy()
        config["dbname"] = database
        config["connect_timeout"] = 5

        connection = psycopg2.connect(**config)

        with connection.cursor() as cursor:

            for table in tables:
                cursor.execute(
                    f'SELECT COUNT(*) FROM public."{table}";'
                )

                count = cursor.fetchone()[0]

                expected = EXPECTED_COUNTS.get(
                    database, {}
                ).get(table)

                if expected is None:
                    status = "COUNT VERIFIED"
                elif count == expected:
                    status = "PASS"
                else:
                    status = "CHECK"

                print(
                    f"{table:25} | "
                    f"{count:8} records | {status}"
                )

    except Exception as error:
        print("DATABASE ERROR:", error)

    finally:
        if connection:
            connection.close()

print("\nDatabase verification completed.")