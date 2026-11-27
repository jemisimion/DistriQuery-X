import hashlib

from optimizer.parser.query_parser import QueryParser
from optimizer.optimizer.distribution_analyzer import DistributionAnalyzer
from optimizer.optimizer.query_optimizer import QueryOptimizer
from optimizer.execution.distributed_executor import DistributedExecutor


class QueryEngine:
    """
    Main orchestration engine for DistriQuery-X.

    Pipeline:
        SQL Query
            ↓
        Query Parser
            ↓
        Distribution Analyzer
            ↓
        Cost-Based Optimizer
            ↓
        Distributed Executor
    """

    def __init__(self):
        self.executor = DistributedExecutor()

    def generate_query_hash(self, query):
        """
        Generate a unique hash for the SQL query.
        """

        normalized_query = " ".join(query.split())

        return hashlib.md5(
            normalized_query.encode()
        ).hexdigest()

    def analyze_query(self, query):
        """
        Parse the query and determine
        which distributed nodes are involved.
        """

        parser = QueryParser(query)

        parsed_query = parser.parse()

        analyzer = DistributionAnalyzer(
            parsed_query["tables"]
        )

        distribution = analyzer.analyze()

        return parsed_query, distribution

    def optimize_query(
        self,
        dataset_size,
        node_count,
        selectivity,
        data_transfer_mb
    ):
        """
        Generate alternative execution plans
        and select the lowest-cost plan.
        """

        optimizer = QueryOptimizer(
            dataset_size=dataset_size,
            node_count=node_count,
            selectivity=selectivity,
            data_transfer_mb=data_transfer_mb
        )

        return optimizer.optimize()

    def execute_node_query(
        self,
        node_name,
        query
    ):
        """
        Execute a query on a specific
        distributed PostgreSQL node.
        """

        return self.executor.execute_query(
            node_name,
            query
        )

    def close(self):
        """
        Close all database connections.
        """

        self.executor.close_connections()


if __name__ == "__main__":

    query = """
    SELECT
        p.product_name,
        SUM(o.amount) AS revenue,
        AVG(r.rating) AS avg_rating,
        SUM(i.stock_quantity) AS available_stock
    FROM orders o
    JOIN products p
        ON o.product_id = p.product_id
    JOIN reviews r
        ON p.product_id = r.product_id
    JOIN inventory i
        ON p.product_id = i.product_id
    WHERE o.region = 'South'
      AND o.order_date >= '2026-01-01'
    GROUP BY p.product_name
    ORDER BY revenue DESC
    LIMIT 20;
    """

    engine = QueryEngine()

    print()
    print("====================================================")
    print("           DISTRIQUERY-X QUERY ENGINE")
    print("====================================================")
    print()

    try:

        # ------------------------------------------------
        # STEP 1: QUERY HASH
        # ------------------------------------------------

        query_hash = engine.generate_query_hash(query)

        print("Query Hash:")
        print(query_hash)

        # ------------------------------------------------
        # STEP 2: PARSE QUERY
        # ------------------------------------------------

        parsed_query, distribution = engine.analyze_query(
            query
        )

        print()
        print("Tables detected:")

        for table in parsed_query["tables"]:
            print("  -", table)

        # ------------------------------------------------
        # STEP 3: DISTRIBUTION ANALYSIS
        # ------------------------------------------------

        print()
        print("Table → Node Mapping:")

        for table, node in distribution[
            "table_node_mapping"
        ].items():

            print(
                f"  {table:<15} → {node}"
            )

        print()
        print(
            "Nodes involved:",
            distribution["nodes_involved"]
        )

        print(
            "Node count:",
            distribution["node_count"]
        )

        # ------------------------------------------------
        # STEP 4: COST-BASED OPTIMIZATION
        # ------------------------------------------------

        optimization = engine.optimize_query(
            dataset_size=100000,
            node_count=distribution["node_count"],
            selectivity=0.20,
            data_transfer_mb=250
        )

        print()
        print("Execution Plans:")

        for index, plan in enumerate(
            optimization["plans"],
            start=1
        ):

            print()
            print(
                f"Plan {index}: "
                f"{plan['plan_name']}"
            )

            print(
                f"  Total Cost: "
                f"{plan['total_cost']}"
            )

            print(
                f"  Estimated Time: "
                f"{plan['estimated_execution_time_ms']} ms"
            )

        # ------------------------------------------------
        # STEP 5: BEST PLAN
        # ------------------------------------------------

        best_plan = optimization[
            "best_plan"
        ]

        print()
        print("🏆 SELECTED PLAN")
        print(
            "Plan:",
            best_plan["plan_name"]
        )

        print(
            "Estimated Cost:",
            best_plan["total_cost"]
        )

        print(
            "Estimated Time:",
            best_plan[
                "estimated_execution_time_ms"
            ],
            "ms"
        )

        # ------------------------------------------------
        # STEP 6: TEST DISTRIBUTED EXECUTION
        # ------------------------------------------------

        print()
        print("Testing distributed nodes...")

        node_queries = {

            "dq_chennai":
                "SELECT COUNT(*) FROM orders;",

            "dq_mumbai":
                "SELECT COUNT(*) FROM products;",

            "dq_delhi":
                "SELECT COUNT(*) FROM reviews;"
        }

        for node, node_query in node_queries.items():

            result = engine.execute_node_query(
                node,
                node_query
            )

            print()
            print(f"Node: {node}")

            print(
                "Rows:",
                result["rows"]
            )

            print(
                "Execution Time:",
                result["execution_time_ms"],
                "ms"
            )

        print()
        print("====================================================")
        print("              QUERY ENGINE COMPLETE")
        print("====================================================")
        print()

    except Exception as e:

        print()
        print("ERROR:")
        print(e)
        print()

    finally:

        engine.close()