import time

from optimizer.execution.distributed_executor import (
    DistributedExecutor
)


class DistributedQueryExecutor:
    """
    Executes a distributed analytical query
    across Chennai, Mumbai and Delhi nodes.
    """

    def __init__(self):
        self.executor = DistributedExecutor()

    def execute(self):

        total_start = time.perf_counter()

        print("\n" + "=" * 55)
        print("       DISTRIQUERY-X DISTRIBUTED QUERY EXECUTOR")
        print("=" * 55)

        # STEP 1: FILTER ORDERS ON CHENNAI

        print("\nSTEP 1: Filtering orders on Chennai...")

        start = time.perf_counter()

        orders_query = """
            SELECT
                order_id,
                product_id,
                quantity,
                amount,
                order_date
            FROM orders
            WHERE region = 'South'
              AND order_date >= '2026-01-01';
        """

        orders_result = self.executor.execute_query(
            "dq_chennai",
            orders_query
        )

        chennai_time = (
            time.perf_counter() - start
        ) * 1000

        orders = orders_result["rows"]

        print("Filtered orders:", len(orders))

        # STEP 2: GET UNIQUE PRODUCT IDS

        product_ids = sorted({
            int(row[1]) for row in orders
        })

        print("Unique product IDs:", len(product_ids))

        # Handle empty results

        if not product_ids:

            total_time = (
                time.perf_counter() - total_start
            ) * 1000

            return {
                "rows": [],
                "timings_ms": {
                    "chennai": round(chennai_time, 3),
                    "mumbai": 0,
                    "delhi": 0,
                    "total": round(total_time, 3)
                },
                "counts": {
                    "filtered_orders": len(orders),
                    "unique_products": 0,
                    "products_returned": 0,
                    "products_with_reviews": 0,
                    "final_rows": 0
                }
            }

        product_id_string = ",".join(
            str(product_id)
            for product_id in product_ids
        )

        # STEP 3: FETCH PRODUCTS AND INVENTORY FROM MUMBAI

        print("\nSTEP 2: Fetching products from Mumbai...")

        mumbai_query = f"""
            SELECT
                p.product_id,
                p.product_name,
                p.price,
                COALESCE(
    SUM(
        GREATEST(
            COALESCE(i.stock_quantity, 0)
            - COALESCE(i.reserved_quantity, 0),
            0
        )
    ),
    0
) AS available_stock
            FROM products p
            LEFT JOIN inventory i
                ON p.product_id = i.product_id
            WHERE p.product_id IN ({product_id_string})
            GROUP BY
                p.product_id,
                p.product_name,
                p.price;
        """

        start = time.perf_counter()

        products_result = self.executor.execute_query(
            "dq_mumbai",
            mumbai_query
        )

        mumbai_time = (
            time.perf_counter() - start
        ) * 1000

        products = products_result["rows"]

        print("Products returned:", len(products))

        # STEP 4: FETCH REVIEWS FROM DELHI

        print("\nSTEP 3: Fetching reviews from Delhi...")

        reviews_query = f"""
            SELECT
                product_id,
                AVG(rating) AS avg_rating
            FROM reviews
            WHERE product_id IN ({product_id_string})
            GROUP BY product_id;
        """

        start = time.perf_counter()

        reviews_result = self.executor.execute_query(
            "dq_delhi",
            reviews_query
        )

        delhi_time = (
            time.perf_counter() - start
        ) * 1000

        reviews = reviews_result["rows"]

        print("Products with reviews:", len(reviews))

        # STEP 5: CREATE LOOKUP DICTIONARIES

        product_lookup = {}

        for row in products:

            product_lookup[int(row[0])] = {
                "product_name": row[1],
                "price": row[2],
                "stock": row[3]
            }

        review_lookup = {}

        for row in reviews:

            review_lookup[int(row[0])] = row[1]

        # STEP 6: PERFORM DISTRIBUTED JOIN

        print("\nSTEP 4: Performing distributed join...")

        results = {}

        for order in orders:

            product_id = int(order[1])
            amount = float(order[3])

            if product_id not in product_lookup:
                continue

            product = product_lookup[product_id]

            avg_rating = review_lookup.get(
                product_id,
                0
            )

            if product_id not in results:

                results[product_id] = {
                    "product_id": product_id,
                    "product_name": product["product_name"],
                    "revenue": 0.0,
                    "avg_rating": (
                        float(avg_rating)
                        if avg_rating is not None
                        else 0.0
                    ),
                    "available_stock": (
                        int(product["stock"])
                        if product["stock"] is not None
                        else 0
                    )
                }

            results[product_id]["revenue"] += amount

        # STEP 7: SORT BY REVENUE

        final_results = list(results.values())

        final_results.sort(
            key=lambda item: item["revenue"],
            reverse=True
        )

        final_results = final_results[:20]

        total_time = (
            time.perf_counter() - total_start
        ) * 1000

        # STEP 8: DISPLAY RESULTS

        print("\nSTEP 5: Top 20 Products\n")

        for result in final_results:

            print(
                result["product_name"],
                "| Revenue:", round(result["revenue"], 2),
                "| Rating:", round(result["avg_rating"], 2),
                "| Stock:", result["available_stock"]
            )

        # PERFORMANCE SUMMARY

        timings = {
            "chennai": round(chennai_time, 3),
            "mumbai": round(mumbai_time, 3),
            "delhi": round(delhi_time, 3),
            "total": round(total_time, 3)
        }

        counts = {
            "filtered_orders": len(orders),
            "unique_products": len(product_ids),
            "products_returned": len(products),
            "products_with_reviews": len(reviews),
            "final_rows": len(final_results)
        }

        print("\n" + "=" * 55)
        print("              EXECUTION SUMMARY")
        print("=" * 55)

        print("Chennai:", timings["chennai"], "ms")
        print("Mumbai :", timings["mumbai"], "ms")
        print("Delhi  :", timings["delhi"], "ms")
        print("Total  :", timings["total"], "ms")
        print("Final rows:", counts["final_rows"])

        print("=" * 55)

        # IMPORTANT: RETURN RESULTS TO STREAMLIT

        return {
            "rows": final_results,
            "timings_ms": timings,
            "counts": counts
        }

    def close(self):

        self.executor.close_connections()


if __name__ == "__main__":

    executor = DistributedQueryExecutor()

    try:
        result = executor.execute()

        print("\nReturned result count:", len(result["rows"]))

    except Exception as error:

        print("\nERROR:", error)

    finally:
        executor.close()