import time
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()


class DistributedExecutor:

    DB_CONFIG = {
        "dq_chennai": {
            "host": os.getenv("POSTGRES_HOST"),
            "port": os.getenv("POSTGRES_PORT"),
            "database": "dq_chennai",
            "user": os.getenv("POSTGRES_USER"),
            "password": os.getenv("POSTGRES_PASSWORD")
        },

        "dq_mumbai": {
            "host": os.getenv("POSTGRES_HOST"),
            "port": os.getenv("POSTGRES_PORT"),
            "database": "dq_mumbai",
            "user": os.getenv("POSTGRES_USER"),
            "password": os.getenv("POSTGRES_PASSWORD")
        },

        "dq_delhi": {
            "host": os.getenv("POSTGRES_HOST"),
            "port": os.getenv("POSTGRES_PORT"),
            "database": "dq_delhi",
            "user": os.getenv("POSTGRES_USER"),
            "password": os.getenv("POSTGRES_PASSWORD")
        }
    }

    def __init__(self):
        self.connections = {}

    def connect_to_node(self, node_name):

        config = self.DB_CONFIG[node_name]

        start_time = time.perf_counter()

        connection = psycopg2.connect(
            host=config["host"],
            port=config["port"],
            database=config["database"],
            user=config["user"],
            password=config["password"]
        )

        elapsed = (time.perf_counter() - start_time) * 1000

        self.connections[node_name] = connection

        return round(elapsed, 3)

    def execute_query(self, node_name, query):

        if node_name not in self.connections:
            self.connect_to_node(node_name)

        connection = self.connections[node_name]

        cursor = connection.cursor()

        start_time = time.perf_counter()

        cursor.execute(query)

        rows = cursor.fetchall()

        elapsed = (time.perf_counter() - start_time) * 1000

        cursor.close()

        return {
            "node": node_name,
            "rows": rows,
            "row_count": len(rows),
            "execution_time_ms": round(elapsed, 3)
        }

    def close_connections(self):

        for connection in self.connections.values():
            connection.close()

        self.connections.clear()


if __name__ == "__main__":

    executor = DistributedExecutor()

    print()
    print("========== DISTRIQUERY-X DISTRIBUTED EXECUTOR ==========")
    print()

    try:

        print("Connecting to Chennai node...")

        time_chennai = executor.connect_to_node(
            "dq_chennai"
        )

        print(
            f"Connected to dq_chennai in "
            f"{time_chennai} ms"
        )

        print()
        print("Connecting to Mumbai node...")

        time_mumbai = executor.connect_to_node(
            "dq_mumbai"
        )

        print(
            f"Connected to dq_mumbai in "
            f"{time_mumbai} ms"
        )

        print()
        print("Connecting to Delhi node...")

        time_delhi = executor.connect_to_node(
            "dq_delhi"
        )

        print(
            f"Connected to dq_delhi in "
            f"{time_delhi} ms"
        )

        print()
        print("Testing Chennai node...")

        result = executor.execute_query(
            "dq_chennai",
            "SELECT COUNT(*) FROM orders;"
        )

        print("Result:", result["rows"])
        print(
            "Execution time:",
            result["execution_time_ms"],
            "ms"
        )

        print()
        print("Testing Mumbai node...")

        result = executor.execute_query(
            "dq_mumbai",
            "SELECT COUNT(*) FROM products;"
        )

        print("Result:", result["rows"])
        print(
            "Execution time:",
            result["execution_time_ms"],
            "ms"
        )

        print()
        print("Testing Delhi node...")

        result = executor.execute_query(
            "dq_delhi",
            "SELECT COUNT(*) FROM reviews;"
        )

        print("Result:", result["rows"])
        print(
            "Execution time:",
            result["execution_time_ms"],
            "ms"
        )

        print()
        print("========================================================")
        print()

    except Exception as e:

        print()
        print("ERROR:")
        print(e)
        print()

    finally:

        executor.close_connections()