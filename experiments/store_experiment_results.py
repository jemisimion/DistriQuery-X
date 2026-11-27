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


def connect():
    return psycopg2.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        database="dq_hyderabad",
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"]
    )


def main():

    conn = connect()
    cursor = conn.cursor()

    query_hash = "54e10af4aae621d5af18f003a3c9d025"

    # -----------------------------------------
    # BASELINE RESULT
    # -----------------------------------------

    cursor.execute("""
        INSERT INTO query_execution_stats
        (
            query_hash,
            query_type,
            dataset_size,
            node_count,
            execution_time_ms,
            cpu_cost,
            io_cost,
            network_cost,
            data_transferred_mb,
            total_cost,
            optimization_applied
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s
        );
    """, (
        query_hash,
        "Baseline Distributed Query",
        100000,
        3,
        62.201,
        29000.0,
        10000.0,
        437.5,
        1.662,
        39437.5,
        False
    ))

    # -----------------------------------------
    # OPTIMIZED RESULT
    # -----------------------------------------

    cursor.execute("""
        INSERT INTO query_execution_stats
        (
            query_hash,
            query_type,
            dataset_size,
            node_count,
            execution_time_ms,
            cpu_cost,
            io_cost,
            network_cost,
            data_transferred_mb,
            total_cost,
            optimization_applied
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s
        );
    """, (
        query_hash,
        "Selection + Projection Pushdown",
        100000,
        3,
        50.531,
        13050.0,
        4500.0,
        153.125,
        1.225,
        17703.125,
        True
    ))

    # -----------------------------------------
    # BASELINE PLAN
    # -----------------------------------------

    cursor.execute("""
        INSERT INTO query_plan_history
        (
            query_hash,
            plan_description,
            estimated_cost,
            estimated_network_mb,
            estimated_execution_ms,
            selected
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s,
            %s,
            %s
        );
    """, (
        query_hash,
        "Normal Distributed Join",
        39437.5,
        1.662,
        39.438,
        False
    ))

    # -----------------------------------------
    # OPTIMIZED PLAN
    # -----------------------------------------

    cursor.execute("""
        INSERT INTO query_plan_history
        (
            query_hash,
            plan_description,
            estimated_cost,
            estimated_network_mb,
            estimated_execution_ms,
            selected
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s,
            %s,
            %s
        );
    """, (
        query_hash,
        "Selection + Projection Pushdown",
        17703.125,
        1.225,
        17.703,
        True
    ))

    conn.commit()

    print()
    print("====================================================")
    print("      DISTRIQUERY-X EXPERIMENT RESULTS STORED")
    print("====================================================")
    print()
    print("Database : dq_hyderabad")
    print()
    print("Execution statistics inserted : 2")
    print("Query plans inserted          : 2")
    print()
    print("Baseline time   : 62.201 ms")
    print("Optimized time  : 50.531 ms")
    print("Improvement     : 18.76%")
    print("Transfer saving : 26.28%")
    print()
    print("====================================================")

    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()