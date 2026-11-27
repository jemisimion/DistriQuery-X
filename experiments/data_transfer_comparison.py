import psycopg2
import os

from dotenv import load_dotenv

load_dotenv()


DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST"),
    "port": os.getenv("POSTGRES_PORT"),
    "user": os.getenv("POSTGRES_USER"),
    "password": os.getenv("POSTGRES_PASSWORD")
}


def connect(database):
    return psycopg2.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        database=database,
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"]
    )


def get_baseline_transfer(chennai, mumbai, delhi):

    print()
    print("Calculating BASELINE data transfer...")

    # ---------------------------------------------
    # CHENNAI
    # ---------------------------------------------

    cursor = chennai.cursor()

    cursor.execute("""
        SELECT
            COALESCE(SUM(pg_column_size(t)), 0)
        FROM (
            SELECT
                order_id,
                product_id,
                quantity,
                amount
            FROM orders
            WHERE region = 'South'
              AND order_date >= '2026-01-01'
        ) t;
    """)

    chennai_bytes = cursor.fetchone()[0]

    cursor.close()

    # Get product IDs
    cursor = chennai.cursor()

    cursor.execute("""
        SELECT DISTINCT product_id
        FROM orders
        WHERE region = 'South'
          AND order_date >= '2026-01-01';
    """)

    product_ids = [
        row[0]
        for row in cursor.fetchall()
    ]

    cursor.close()

    product_id_string = ",".join(
        str(x) for x in product_ids
    )

    # ---------------------------------------------
    # MUMBAI
    # ---------------------------------------------

    cursor = mumbai.cursor()

    cursor.execute(
        f"""
        SELECT
            COALESCE(SUM(pg_column_size(t)), 0)
        FROM (
            SELECT
                product_id,
                product_name,
                price
            FROM products
            WHERE product_id IN ({product_id_string})
        ) t;
        """
    )

    mumbai_bytes = cursor.fetchone()[0]

    cursor.close()

    # ---------------------------------------------
    # DELHI
    # ---------------------------------------------

    cursor = delhi.cursor()

    cursor.execute(
        f"""
        SELECT
            COALESCE(SUM(pg_column_size(t)), 0)
        FROM (
            SELECT
                product_id,
                rating
            FROM reviews
            WHERE product_id IN ({product_id_string})
        ) t;
        """
    )

    delhi_bytes = cursor.fetchone()[0]

    cursor.close()

    total_bytes = (
        chennai_bytes
        + mumbai_bytes
        + delhi_bytes
    )

    return {
        "chennai": chennai_bytes,
        "mumbai": mumbai_bytes,
        "delhi": delhi_bytes,
        "total": total_bytes
    }


def get_optimized_transfer(chennai, mumbai, delhi):

    print()
    print("Calculating OPTIMIZED data transfer...")

    # ---------------------------------------------
    # CHENNAI
    # Selection + aggregation pushdown
    # ---------------------------------------------

    cursor = chennai.cursor()

    cursor.execute("""
        SELECT
            COALESCE(SUM(pg_column_size(t)), 0)
        FROM (
            SELECT
                product_id,
                SUM(amount) AS revenue
            FROM orders
            WHERE region = 'South'
              AND order_date >= '2026-01-01'
            GROUP BY product_id
        ) t;
    """)

    chennai_bytes = cursor.fetchone()[0]

    cursor.close()

    # Get product IDs after pushdown
    cursor = chennai.cursor()

    cursor.execute("""
        SELECT product_id
        FROM orders
        WHERE region = 'South'
          AND order_date >= '2026-01-01'
        GROUP BY product_id;
    """)

    product_ids = [
        row[0]
        for row in cursor.fetchall()
    ]

    cursor.close()

    product_id_string = ",".join(
        str(x) for x in product_ids
    )

    # ---------------------------------------------
    # MUMBAI
    # Projection pushdown
    # ---------------------------------------------

    cursor = mumbai.cursor()

    cursor.execute(
        f"""
        SELECT
            COALESCE(SUM(pg_column_size(t)), 0)
        FROM (
            SELECT
                product_id,
                product_name
            FROM products
            WHERE product_id IN ({product_id_string})
        ) t;
        """
    )

    mumbai_bytes = cursor.fetchone()[0]

    cursor.close()

    # ---------------------------------------------
    # DELHI
    # Projection pushdown
    # ---------------------------------------------

    cursor = delhi.cursor()

    cursor.execute(
        f"""
        SELECT
            COALESCE(SUM(pg_column_size(t)), 0)
        FROM (
            SELECT
                product_id,
                rating
            FROM reviews
            WHERE product_id IN ({product_id_string})
        ) t;
        """
    )

    delhi_bytes = cursor.fetchone()[0]

    cursor.close()

    total_bytes = (
        chennai_bytes
        + mumbai_bytes
        + delhi_bytes
    )

    return {
        "chennai": chennai_bytes,
        "mumbai": mumbai_bytes,
        "delhi": delhi_bytes,
        "total": total_bytes
    }


def bytes_to_mb(value):

    return value / (
        1024 * 1024
    )


def main():

    print()
    print("====================================================")
    print("       DISTRIQUERY-X DATA TRANSFER ANALYSIS")
    print("====================================================")

    chennai = connect("dq_chennai")
    mumbai = connect("dq_mumbai")
    delhi = connect("dq_delhi")

    try:

        baseline = get_baseline_transfer(
            chennai,
            mumbai,
            delhi
        )

        optimized = get_optimized_transfer(
            chennai,
            mumbai,
            delhi
        )

        baseline_mb = bytes_to_mb(
            baseline["total"]
        )

        optimized_mb = bytes_to_mb(
            optimized["total"]
        )

        reduction = (
            (baseline_mb - optimized_mb)
            / baseline_mb
        ) * 100

        print()
        print("====================================================")
        print("                 BASELINE")
        print("====================================================")

        print(
            f"Chennai : {bytes_to_mb(baseline['chennai']):.3f} MB"
        )

        print(
            f"Mumbai  : {bytes_to_mb(baseline['mumbai']):.3f} MB"
        )

        print(
            f"Delhi   : {bytes_to_mb(baseline['delhi']):.3f} MB"
        )

        print(
            f"TOTAL   : {baseline_mb:.3f} MB"
        )

        print()
        print("====================================================")
        print("                 OPTIMIZED")
        print("====================================================")

        print(
            f"Chennai : {bytes_to_mb(optimized['chennai']):.3f} MB"
        )

        print(
            f"Mumbai  : {bytes_to_mb(optimized['mumbai']):.3f} MB"
        )

        print(
            f"Delhi   : {bytes_to_mb(optimized['delhi']):.3f} MB"
        )

        print(
            f"TOTAL   : {optimized_mb:.3f} MB"
        )

        print()
        print("====================================================")
        print("              TRANSFER REDUCTION")
        print("====================================================")

        print(
            f"Data transfer reduction: {reduction:.2f}%"
        )

        print(
            f"Data saved: "
            f"{baseline_mb - optimized_mb:.3f} MB"
        )

        print("====================================================")

    finally:

        chennai.close()
        mumbai.close()
        delhi.close()


if __name__ == "__main__":
    main()