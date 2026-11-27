from pathlib import Path
import sys
import json

import psycopg2
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = PROJECT_ROOT / "frontend"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

app = Flask(__name__)

# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DB_CONFIG = {
    "user": "postgres",
    "password": None,
    "host": "localhost",
    "port": 5432,
}

import os

DB_CONFIG["user"] = os.getenv("POSTGRES_USER", "postgres")
DB_CONFIG["password"] = os.getenv("POSTGRES_PASSWORD")
DB_CONFIG["host"] = os.getenv("POSTGRES_HOST", "localhost")
DB_CONFIG["port"] = int(os.getenv("POSTGRES_PORT", "5432"))

DATABASES = {
    "Chennai": "dq_chennai",
    "Mumbai": "dq_mumbai",
    "Delhi": "dq_delhi",
    "Hyderabad": "dq_hyderabad",
}


def connect_to_database(database_name):
    """Open a connection to one PostgreSQL database."""
    config = DB_CONFIG.copy()
    config["dbname"] = database_name
    config["connect_timeout"] = 3
    return psycopg2.connect(**config)


def make_json_safe(value):
    """Convert Decimal and other non-JSON values to safe values."""
    return json.loads(json.dumps(value, default=str))


# --------------------------------------------------
# FRONTEND ROUTES
# --------------------------------------------------

@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def frontend_files(filename):
    return send_from_directory(FRONTEND_DIR, filename)


# --------------------------------------------------
# NODE STATUS API
# --------------------------------------------------

@app.route("/api/nodes", methods=["GET"])
def get_nodes():
    node_results = []

    for region, database_name in DATABASES.items():
        connection = None

        try:
            connection = connect_to_database(database_name)

            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
                cursor.fetchone()

            node_results.append({
                "region": region,
                "database": database_name,
                "status": "Online",
            })

        except Exception as error:
            node_results.append({
                "region": region,
                "database": database_name,
                "status": "Offline",
                "error": str(error),
            })

        finally:
            if connection:
                connection.close()

    online_count = sum(
        1 for node in node_results if node["status"] == "Online"
    )

    return jsonify({
        "nodes": node_results,
        "online": online_count,
        "total": len(node_results),
    })


# --------------------------------------------------
# QUERY ANALYSIS API
# --------------------------------------------------

@app.route("/api/analyze", methods=["POST"])
def analyze_query():
    data = request.get_json(silent=True) or {}
    query = data.get("query", "").strip()

    if not query:
        return jsonify({"error": "Please enter an SQL query."}), 400

    engine = None

    try:
        from backend.query_engine import QueryEngine

        engine = QueryEngine()

        # Parse SQL and identify distributed database nodes.
        parsed_query, distribution = engine.analyze_query(query)

        # Read the node names returned by the distribution analyzer.
        node_names = set()

        def collect_nodes(value):
            if isinstance(value, str) and value.startswith("dq_"):
                node_names.add(value)

            elif isinstance(value, dict):
                for item in value.values():
                    collect_nodes(item)

            elif isinstance(value, (list, tuple, set)):
                for item in value:
                    collect_nodes(item)

        collect_nodes(distribution)

        # Existing project experiment defaults.
        node_count = len(node_names) if node_names else 3

        plans = engine.optimize_query(
            dataset_size=100000,
            node_count=node_count,
            selectivity=0.2,
            data_transfer_mb=250,
        )

        response = {
            "parsed_query": parsed_query,
            "distribution": distribution,
            "plans": plans,
            "node_count": node_count,
        }

        return jsonify(make_json_safe(response))

    except Exception as error:
        app.logger.exception("Query analysis failed")
        return jsonify({
            "error": str(error),
            "stage": "Query analysis",
        }), 500

    finally:
        if engine:
            try:
                engine.close()
            except Exception:
                app.logger.warning("Could not close query engine connections.")


# --------------------------------------------------
# REAL DISTRIBUTED QUERY EXECUTION API
# --------------------------------------------------

@app.route("/api/execute", methods=["POST"])
def execute_distributed_query():
    try:
        from optimizer.execution.distributed_query_executor import (
            DistributedQueryExecutor
        )

        executor = DistributedQueryExecutor()

        try:
            result = executor.execute()
        finally:
            close_method = getattr(executor, "close", None)
            if callable(close_method):
                close_method()

        if result is None:
            return jsonify({
                "error": (
                    "The distributed executor completed without returning "
                    "a result. Its execute() method must return the rows, "
                    "timings_ms and counts."
                )
            }), 500

        return jsonify(make_json_safe(result))

    except Exception as error:
        app.logger.exception("Distributed execution failed")
        return jsonify({
            "error": str(error),
            "stage": "Distributed execution",
        }), 500


# --------------------------------------------------
# PERFORMANCE API
# --------------------------------------------------

@app.route("/api/performance", methods=["GET"])
def get_performance():
    # These are the measured results from the controlled
    # 10-run experiment (V2).
    experiment = {
        "baseline_average_ms": 62.201,
        "optimized_average_ms": 50.531,
        "average_improvement_percent": 18.76,
        "median_improvement_percent": 20.26,
        "baseline_data_mb": 1.662,
        "optimized_data_mb": 1.225,
        "data_reduction_percent": 26.28,
        "baseline_runs": [
            64.126, 60.379, 62.537, 59.482, 60.940,
            59.765, 63.677, 62.693, 68.524, 59.892
        ],
        "optimized_runs": [
            48.613, 49.257, 48.502, 49.205, 48.388,
            54.448, 49.086, 49.680, 55.475, 52.653
        ],
    }

    history = []
    connection = None

    try:
        connection = connect_to_database("dq_hyderabad")

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    query_type,
                    execution_time_ms,
                    data_transferred_mb,
                    total_cost,
                    optimization_applied,
                    execution_date
                FROM query_execution_stats
                ORDER BY execution_id DESC
                LIMIT 10;
            """)

            columns = [description[0] for description in cursor.description]

            for row in cursor.fetchall():
                history.append(dict(zip(columns, row)))

    except Exception as error:
        # The dashboard can still show the recorded V2 experiment
        # even when query-history retrieval is unavailable.
        app.logger.warning("Could not load query history: %s", error)

    finally:
        if connection:
            connection.close()

    return jsonify(make_json_safe({
        "experiment": experiment,
        "history": history,
    }))


# --------------------------------------------------
# START SERVER
# --------------------------------------------------

if __name__ == "__main__":
    print("\nDistriQuery-X Flask backend starting...")
    print("Frontend: http://127.0.0.1:5000")
    print("API:      http://127.0.0.1:5000/api/nodes\n")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
    )