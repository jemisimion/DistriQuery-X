import time
import statistics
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


def baseline_execution(chennai, mumbai, delhi):

    start = time.perf_counter()

    # Fetch filtered orders
    cursor = chennai.cursor()

    cursor.execute("""
        SELECT
            order_id,
            product_id,
            quantity,
            amount
        FROM orders
        WHERE region = 'South'
          AND order_date >= '2026-01-01';
    """)

    orders = cursor.fetchall()
    cursor.close()

    product_ids = list(set(row[1] for row in orders))

    product_id_string = ",".join(
        str(x) for x in product_ids
    )

    # Fetch products
    cursor = mumbai.cursor()

    cursor.execute(
        f"""
        SELECT
            product_id,
            product_name,
            price
        FROM products
        WHERE product_id IN ({product_id_string});
        """
    )

    products = cursor.fetchall()
    cursor.close()

    # Fetch reviews
    cursor = delhi.cursor()

    cursor.execute(
        f"""
        SELECT
            product_id,
            rating
        FROM reviews
        WHERE product_id IN ({product_id_string});
        """
    )

    reviews = cursor.fetchall()
    cursor.close()

    elapsed = (
        time.perf_counter() - start
    ) * 1000

    return elapsed


def optimized_execution(chennai, mumbai, delhi):

    start = time.perf_counter()

    # Selection pushdown + aggregation
    cursor = chennai.cursor()

    cursor.execute("""
        SELECT
            product_id,
            SUM(amount) AS revenue
        FROM orders
        WHERE region = 'South'
          AND order_date >= '2026-01-01'
        GROUP BY product_id;
    """)

    order_summary = cursor.fetchall()
    cursor.close()

    product_ids = [
        row[0]
        for row in order_summary
    ]

    product_id_string = ",".join(
        str(x) for x in product_ids
    )

    # Projection pushdown
    cursor = mumbai.cursor()

    cursor.execute(
        f"""
        SELECT
            product_id,
            product_name
        FROM products
        WHERE product_id IN ({product_id_string});
        """
    )

    products = cursor.fetchall()
    cursor.close()

    # Projection pushdown
    cursor = delhi.cursor()

    cursor.execute(
        f"""
        SELECT
            product_id,
            rating
        FROM reviews
        WHERE product_id IN ({product_id_string});
        """
    )

    reviews = cursor.fetchall()
    cursor.close()

    elapsed = (
        time.perf_counter() - start
    ) * 1000

    return elapsed


def main():

    print()
    print("====================================================")
    print("   DISTRIQUERY-X CONTROLLED PERFORMANCE EXPERIMENT")
    print("====================================================")

    print()
    print("Connecting to distributed nodes...")

    chennai = connect("dq_chennai")
    mumbai = connect("dq_mumbai")
    delhi = connect("dq_delhi")

    print("All connections established.")

    # ------------------------------------------------
    # WARM-UP
    # ------------------------------------------------

    print()
    print("Running warm-up executions...")

    for i in range(3):

        baseline_execution(
            chennai,
            mumbai,
            delhi
        )

        optimized_execution(
            chennai,
            mumbai,
            delhi
        )

        print(
            f"Warm-up {i + 1}/3 completed"
        )

    print()
    print("Warm-up completed.")

    # ------------------------------------------------
    # EXPERIMENT
    # ------------------------------------------------

    runs = 10

    baseline_times = []
    optimized_times = []

    print()
    print("Starting controlled experiment...")
    print()

    for i in range(1, runs + 1):

        # Alternate execution order
        # to reduce ordering bias.

        if i % 2 == 1:

            baseline_time = baseline_execution(
                chennai,
                mumbai,
                delhi
            )

            optimized_time = optimized_execution(
                chennai,
                mumbai,
                delhi
            )

        else:

            optimized_time = optimized_execution(
                chennai,
                mumbai,
                delhi
            )

            baseline_time = baseline_execution(
                chennai,
                mumbai,
                delhi
            )

        baseline_times.append(
            baseline_time
        )

        optimized_times.append(
            optimized_time
        )

        improvement = (
            (baseline_time - optimized_time)
            / baseline_time
        ) * 100

        print(
            f"Run {i:2d} | "
            f"Baseline: {baseline_time:8.3f} ms | "
            f"Optimized: {optimized_time:8.3f} ms | "
            f"Change: {improvement:7.2f}%"
        )

    # ------------------------------------------------
    # STATISTICS
    # ------------------------------------------------

    baseline_avg = statistics.mean(
        baseline_times
    )

    optimized_avg = statistics.mean(
        optimized_times
    )

    baseline_median = statistics.median(
        baseline_times
    )

    optimized_median = statistics.median(
        optimized_times
    )

    baseline_min = min(
        baseline_times
    )

    optimized_min = min(
        optimized_times
    )

    baseline_max = max(
        baseline_times
    )

    optimized_max = max(
        optimized_times
    )

    baseline_std = statistics.stdev(
        baseline_times
    )

    optimized_std = statistics.stdev(
        optimized_times
    )

    average_improvement = (
        (baseline_avg - optimized_avg)
        / baseline_avg
    ) * 100

    median_improvement = (
        (baseline_median - optimized_median)
        / baseline_median
    ) * 100

    # ------------------------------------------------
    # RESULTS
    # ------------------------------------------------

    print()
    print("====================================================")
    print("              CONTROLLED RESULTS")
    print("====================================================")

    print()
    print("                    BASELINE     OPTIMIZED")
    print("----------------------------------------------------")

    print(
        f"Average          {baseline_avg:10.3f}"
        f"     {optimized_avg:10.3f} ms"
    )

    print(
        f"Median           {baseline_median:10.3f}"
        f"     {optimized_median:10.3f} ms"
    )

    print(
        f"Minimum          {baseline_min:10.3f}"
        f"     {optimized_min:10.3f} ms"
    )

    print(
        f"Maximum          {baseline_max:10.3f}"
        f"     {optimized_max:10.3f} ms"
    )

    print(
        f"Std Deviation    {baseline_std:10.3f}"
        f"     {optimized_std:10.3f} ms"
    )

    print()
    print("Average improvement:")
    print(
        f"{average_improvement:.2f}%"
    )

    print()
    print("Median improvement:")
    print(
        f"{median_improvement:.2f}%"
    )

    print()
    print("====================================================")

    chennai.close()
    mumbai.close()
    delhi.close()

    print("Database connections closed.")


if __name__ == "__main__":
    main()