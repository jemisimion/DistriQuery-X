class DistributionAnalyzer:
    """
    Maps database tables to their distributed PostgreSQL nodes.
    """

    TABLE_NODE_MAP = {
        "customers": "dq_chennai",
        "orders": "dq_chennai",

        "products": "dq_mumbai",
        "sellers": "dq_mumbai",
        "inventory": "dq_mumbai",

        "reviews": "dq_delhi",
        "payments": "dq_delhi",
        "delivery": "dq_delhi",

        "regional_sales": "dq_hyderabad",
        "product_analytics": "dq_hyderabad",
        "query_execution_stats": "dq_hyderabad",
        "query_plan_history": "dq_hyderabad"
    }

    def __init__(self, tables):
        self.tables = tables

    def map_tables_to_nodes(self):
        mapping = {}

        for table in self.tables:
            node = self.TABLE_NODE_MAP.get(
                table.lower(),
                "unknown"
            )

            mapping[table] = node

        return mapping

    def get_unique_nodes(self):
        mapping = self.map_tables_to_nodes()

        return list(set(mapping.values()))

    def analyze(self):
        mapping = self.map_tables_to_nodes()
        nodes = self.get_unique_nodes()

        return {
            "table_node_mapping": mapping,
            "nodes_involved": nodes,
            "node_count": len(nodes)
        }


if __name__ == "__main__":

    tables = [
        "orders",
        "products",
        "reviews",
        "inventory"
    ]

    analyzer = DistributionAnalyzer(tables)

    result = analyzer.analyze()

    print("\n========== DISTRIBUTION ANALYZER ==========\n")

    print("Table → Node Mapping:")

    for table, node in result["table_node_mapping"].items():
        print(f"  {table:<15} → {node}")

    print("\nNodes involved:")

    for node in result["nodes_involved"]:
        print(f"  - {node}")

    print("\nTotal nodes involved:")
    print(f"  {result['node_count']}")

    print("\n===========================================\n")