import re


class QueryParser:
    """
    SQL query parser for DistriQuery-X.
    """

    def __init__(self, query):
        self.query = query.strip()
        self.normalized_query = " ".join(self.query.split())

    def parse_tables(self):
        pattern = r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)"

        tables = re.findall(
            pattern,
            self.normalized_query,
            flags=re.IGNORECASE
        )

        return list(dict.fromkeys(tables))

    def parse_joins(self):
        pattern = (
            r"\bJOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)"
            r"(?:\s+[a-zA-Z_][a-zA-Z0-9_]*)?"
            r"\s+ON\s+(.+?)"
            r"(?=\s+(?:JOIN|WHERE|GROUP BY|ORDER BY|LIMIT)\b|$)"
        )

        matches = re.findall(
            pattern,
            self.normalized_query,
            flags=re.IGNORECASE
        )

        joins = []

        for table, condition in matches:
            joins.append({
                "table": table,
                "condition": condition.strip()
            })

        return joins

    def parse_where(self):
        pattern = (
            r"\bWHERE\s+(.+?)"
            r"(?=\s+(?:GROUP BY|ORDER BY|LIMIT)\b|$)"
        )

        match = re.search(
            pattern,
            self.normalized_query,
            flags=re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

        return None

    def parse_group_by(self):
        pattern = (
            r"\bGROUP BY\s+(.+?)"
            r"(?=\s+(?:ORDER BY|LIMIT)\b|$)"
        )

        match = re.search(
            pattern,
            self.normalized_query,
            flags=re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

        return None

    def parse_order_by(self):
        pattern = (
            r"\bORDER BY\s+(.+?)"
            r"(?=\s+LIMIT\b|$)"
        )

        match = re.search(
            pattern,
            self.normalized_query,
            flags=re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

        return None

    def parse_limit(self):
        pattern = r"\bLIMIT\s+(\d+)"

        match = re.search(
            pattern,
            self.normalized_query,
            flags=re.IGNORECASE
        )

        if match:
            return int(match.group(1))

        return None

    def parse(self):
        return {
            "query": self.query,
            "tables": self.parse_tables(),
            "joins": self.parse_joins(),
            "where": self.parse_where(),
            "group_by": self.parse_group_by(),
            "order_by": self.parse_order_by(),
            "limit": self.parse_limit()
        }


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

    parser = QueryParser(query)

    result = parser.parse()

    print("\n========== DISTRIQUERY-X QUERY PARSER ==========\n")

    print("Tables:")
    for table in result["tables"]:
        print("  -", table)

    print("\nJoins:")
    for join in result["joins"]:
        print("  -", join["table"])
        print("    Condition:", join["condition"])

    print("\nWHERE:")
    print(" ", result["where"])

    print("\nGROUP BY:")
    print(" ", result["group_by"])

    print("\nORDER BY:")
    print(" ", result["order_by"])

    print("\nLIMIT:")
    print(" ", result["limit"])

    print("\n===============================================\n")