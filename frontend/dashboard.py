import os
import sys
import pandas as pd
import psycopg2
import streamlit as st
from dotenv import load_dotenv

# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

load_dotenv(
    os.path.join(PROJECT_ROOT, ".env")
)

from backend.query_engine import QueryEngine
from optimizer.execution.distributed_query_executor import (
    DistributedQueryExecutor
)

# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="DistriQuery-X",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown(
    """
    <style>

    /* ------------------------------
       GLOBAL
    ------------------------------ */

    .stApp {
        background:
            linear-gradient(
                135deg,
                #f5f7fb 0%,
                #eef3fa 45%,
                #f8fafc 100%
            );
    }

    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    /* ------------------------------
       HEADER
    ------------------------------ */

    .hero {
        padding: 28px 32px;
        border-radius: 20px;
        margin-bottom: 25px;

        background:
            linear-gradient(
                135deg,
                #0f172a,
                #172554,
                #1e3a8a
            );

        box-shadow:
            0 12px 30px rgba(15, 23, 42, 0.18);

        color: white;
    }

    .hero-title {
        font-size: 38px;
        font-weight: 800;
        margin-bottom: 5px;
        letter-spacing: -1px;
    }

    .hero-subtitle {
        font-size: 17px;
        opacity: 0.88;
    }

    .hero-badge {
        display: inline-block;
        margin-top: 15px;
        padding: 7px 14px;
        border-radius: 20px;
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.18);
        font-size: 13px;
    }

    /* ------------------------------
       SECTION HEADERS
    ------------------------------ */

    .section-title {
        font-size: 24px;
        font-weight: 750;
        color: #0f172a;
        margin-top: 15px;
        margin-bottom: 12px;
    }

    .section-description {
        color: #64748b;
        margin-bottom: 18px;
    }

    /* ------------------------------
       NODE CARDS
    ------------------------------ */

    .node-card {
        padding: 20px;
        border-radius: 16px;
        background: white;
        border: 1px solid #e2e8f0;
        box-shadow:
            0 6px 18px rgba(15, 23, 42, 0.07);
        min-height: 145px;
    }

    .node-title {
        font-size: 19px;
        font-weight: 750;
        color: #0f172a;
    }

    .node-db {
        color: #64748b;
        font-size: 13px;
        margin-top: 4px;
    }

    .node-status {
        margin-top: 16px;
        font-weight: 650;
    }

    /* ------------------------------
       KPI CARDS
    ------------------------------ */

    .metric-card {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 20px;
        box-shadow:
            0 6px 18px rgba(15, 23, 42, 0.06);
    }

    .metric-label {
        color: #64748b;
        font-size: 13px;
        font-weight: 600;
    }

    .metric-value {
        color: #0f172a;
        font-size: 29px;
        font-weight: 800;
        margin-top: 5px;
    }

    /* ------------------------------
       BEST PLAN
    ------------------------------ */

    .best-plan {
        padding: 24px;
        border-radius: 18px;
        background:
            linear-gradient(
                135deg,
                #ecfdf5,
                #f0fdf4
            );

        border: 1px solid #86efac;

        box-shadow:
            0 8px 22px rgba(22, 101, 52, 0.08);
    }

    .best-plan-title {
        color: #166534;
        font-size: 23px;
        font-weight: 800;
    }

    .best-plan-text {
        color: #166534;
        margin-top: 6px;
    }

    /* ------------------------------
       INFO CARDS
    ------------------------------ */

    .info-card {
        background: white;
        border-radius: 16px;
        border: 1px solid #e2e8f0;
        padding: 20px;
        margin-bottom: 12px;
    }

    .info-title {
        font-size: 17px;
        font-weight: 750;
        color: #1e293b;
    }

    .info-text {
        color: #64748b;
        margin-top: 6px;
    }

    /* ------------------------------
       FLOW
    ------------------------------ */

    .flow-box {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 24px;
        text-align: center;
        box-shadow:
            0 6px 18px rgba(15, 23, 42, 0.05);
    }

    .flow-step {
        display: inline-block;
        padding: 10px 15px;
        margin: 5px;
        border-radius: 10px;
        background: #eff6ff;
        color: #1e40af;
        border: 1px solid #bfdbfe;
        font-weight: 650;
    }

    .arrow {
        color: #64748b;
        font-size: 20px;
        font-weight: bold;
    }

    /* ------------------------------
       SIDEBAR
    ------------------------------ */

    [data-testid="stSidebar"] {
        background:
            linear-gradient(
                180deg,
                #0f172a,
                #172554
            );
    }

    [data-testid="stSidebar"] * {
        color: #e2e8f0;
    }

    /* ------------------------------
       BUTTONS
    ------------------------------ */

    .stButton > button {
        border-radius: 10px;
        font-weight: 700;
        min-height: 44px;
    }

    /* ------------------------------
       DATAFRAME
    ------------------------------ */

    [data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
    }

    </style>
    """,
    unsafe_allow_html=True
)

# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DB_CONFIG = {

    "dq_chennai": {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5432"),
        "database": "dq_chennai",
        "user": os.getenv("POSTGRES_USER", "postgres"),
        "password": os.getenv("POSTGRES_PASSWORD")
    },

    "dq_mumbai": {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5432"),
        "database": "dq_mumbai",
        "user": os.getenv("POSTGRES_USER", "postgres"),
        "password": os.getenv("POSTGRES_PASSWORD")
    },

    "dq_delhi": {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5432"),
        "database": "dq_delhi",
        "user": os.getenv("POSTGRES_USER", "postgres"),
        "password": os.getenv("POSTGRES_PASSWORD")
    },

    "dq_hyderabad": {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5432"),
        "database": "dq_hyderabad",
        "user": os.getenv("POSTGRES_USER", "postgres"),
        "password": os.getenv("POSTGRES_PASSWORD")
    }
}

# ============================================================
# TABLE MAPPING
# ============================================================

TABLE_MAPPING = {

    "dq_chennai": [
        "customers",
        "orders"
    ],

    "dq_mumbai": [
        "products",
        "sellers",
        "inventory"
    ],

    "dq_delhi": [
        "reviews",
        "payments",
        "delivery"
    ],

    "dq_hyderabad": [
        "regional_sales",
        "product_analytics",
        "query_execution_stats",
        "query_plan_history"
    ]
}

NODE_LOCATIONS = {
    "dq_chennai": "Chennai",
    "dq_mumbai": "Mumbai",
    "dq_delhi": "Delhi",
    "dq_hyderabad": "Hyderabad"
}

# ============================================================
# DATABASE FUNCTIONS
# ============================================================

def get_connection(node):

    config = DB_CONFIG[node]

    return psycopg2.connect(
        host=config["host"],
        port=config["port"],
        database=config["database"],
        user=config["user"],
        password=config["password"],
        connect_timeout=5
    )


def test_connection(node):

    connection = None

    try:

        connection = get_connection(node)

        return True

    except Exception:

        return False

    finally:

        if connection:
            connection.close()


def get_table_count(node, table):

    connection = None

    try:

        connection = get_connection(node)

        cursor = connection.cursor()

        cursor.execute(
            f"SELECT COUNT(*) FROM {table}"
        )

        count = cursor.fetchone()[0]

        cursor.close()

        return count

    except Exception:

        return None

    finally:

        if connection:
            connection.close()


# ============================================================
# HERO HEADER
# ============================================================

st.markdown(
    """
    <div class="hero">

        <div class="hero-title">
            🛰️ DistriQuery-X
        </div>

        <div class="hero-subtitle">
            Intelligent Distributed Query Optimization System
        </div>

        <div class="hero-badge">
            PostgreSQL Distributed DBMS • Cost-Based Optimization
        </div>

    </div>
    """,
    unsafe_allow_html=True
)

# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown(
        """
        <h2>🛰️ DistriQuery-X</h2>
        <p>Distributed Database Intelligence</p>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### Navigation")

    st.markdown(
        """
        🗄️ Database Nodes

        🔍 Query Analysis

        ⚙️ Query Optimization

        🚀 Distributed Execution

        📊 Performance

        🧾 Query History
        """
    )

    st.divider()

    st.markdown("### Architecture")

    st.markdown(
        """
        **PostgreSQL**

        ↓

        **4 Distributed Nodes**

        ↓

        **Query Parser**

        ↓

        **Distribution Analyzer**

        ↓

        **Cost Optimizer**

        ↓

        **Best Execution Plan**
        """
    )

# ============================================================
# SYSTEM OVERVIEW
# ============================================================

st.markdown(
    '<div class="section-title">System Overview</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Distributed e-commerce database architecture powered by PostgreSQL.'
    '</div>',
    unsafe_allow_html=True
)

overview1, overview2, overview3, overview4 = st.columns(4)

with overview1:

    st.metric(
        "Database Nodes",
        "4"
    )

with overview2:

    st.metric(
        "Distributed Tables",
        "12"
    )

with overview3:

    st.metric(
        "Data Records",
        "200,500"
    )

with overview4:

    st.metric(
        "Optimization",
        "Cost-Based"
    )

st.divider()

# ============================================================
# DATABASE NODES
# ============================================================

st.markdown(
    '<div class="section-title">🗄️ Distributed PostgreSQL Nodes</div>',
    unsafe_allow_html=True
)

node_cols = st.columns(4)

for index, node in enumerate(DB_CONFIG):

    connected = test_connection(node)

    with node_cols[index]:

        status = (
            "🟢 ONLINE"
            if connected
            else "🔴 OFFLINE"
        )

        st.markdown(
            f"""
            <div class="node-card">

                <div class="node-title">
                    {NODE_LOCATIONS[node]}
                </div>

                <div class="node-db">
                    PostgreSQL • {node}
                </div>

                <div class="node-status">
                    {status}
                </div>

                <div class="node-db">
                    {len(TABLE_MAPPING[node])} tables
                </div>

            </div>
            """,
            unsafe_allow_html=True
        )

st.divider()

# ============================================================
# DATABASE SCHEMA
# ============================================================

st.markdown(
    '<div class="section-title">🧩 Distributed Database Schema</div>',
    unsafe_allow_html=True
)

schema_rows = []

for node, tables in TABLE_MAPPING.items():

    for table in tables:

        schema_rows.append(
            {
                "Database": node,
                "Location": NODE_LOCATIONS[node],
                "Table": table
            }
        )

schema_df = pd.DataFrame(schema_rows)

st.dataframe(
    schema_df,
    width="stretch",
    hide_index=True
)

# ============================================================
# QUERY SECTION
# ============================================================

st.divider()

st.markdown(
    '<div class="section-title">🔍 Query Intelligence</div>',
    unsafe_allow_html=True
)

tabs = st.tabs(
    [
        "SQL Query",
        "Optimization",
        "Distributed Execution",
        "Performance"
    ]
)

# ============================================================
# TAB 1 - SQL QUERY
# ============================================================

with tabs[0]:

    st.subheader("Distributed SQL Query")

    default_query = """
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

    query = st.text_area(
        "SQL Query",
        value=default_query,
        height=300
    )

    analyze_button = st.button(
        "🔍 Analyze SQL Query",
        type="primary",
        width="stretch"
    )

    if analyze_button:

        engine = None

        try:

            engine = QueryEngine()

            parsed_query, distribution = (
                engine.analyze_query(query)
            )

            st.success(
                "Query parsed successfully."
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Tables",
                len(parsed_query["tables"])
            )

            c2.metric(
                "Distributed Nodes",
                distribution["node_count"]
            )

            c3.metric(
                "Query Type",
                "SELECT"
            )

            st.subheader(
                "Table → PostgreSQL Node"
            )

            mapping_rows = []

            for table, node in distribution[
                "table_node_mapping"
            ].items():

                mapping_rows.append(
                    {
                        "Table": table,
                        "PostgreSQL Node": node,
                        "Location": NODE_LOCATIONS.get(
                            node,
                            "Unknown"
                        )
                    }
                )

            st.dataframe(
                pd.DataFrame(mapping_rows),
                width="stretch",
                hide_index=True
            )

            with st.expander(
                "View Parsed Query Details"
            ):

                st.json(parsed_query)

            st.session_state["parsed_query"] = parsed_query
            st.session_state["distribution"] = distribution
            st.session_state["query_text"] = query

        except Exception as error:

            st.error(
                "Query analysis failed."
            )

            st.exception(error)

        finally:

            if engine:

                try:
                    engine.close()
                except Exception:
                    pass

# ============================================================
# TAB 2 - OPTIMIZATION
# ============================================================

with tabs[1]:

    st.subheader(
        "⚙️ Cost-Based Query Optimization"
    )

    st.write(
        "The optimizer compares alternative distributed "
        "execution strategies and selects the lowest-cost plan."
    )

    if (
        "distribution" not in st.session_state
    ):

        st.info(
            "Analyze an SQL query first."
        )

    else:

        engine = None

        try:

            engine = QueryEngine()

            distribution = st.session_state[
                "distribution"
            ]

            optimization = engine.optimize_query(
                dataset_size=100000,
                node_count=distribution["node_count"],
                selectivity=0.20,
                data_transfer_mb=250
            )

            plans = optimization["plans"]

            plan_rows = []

            for index, plan in enumerate(
                plans,
                start=1
            ):

                plan_rows.append(
                    {
                        "Plan": index,
                        "Strategy": plan["plan_name"],
                        "CPU Cost": plan["cpu_cost"],
                        "I/O Cost": plan["io_cost"],
                        "Network Cost": plan["network_cost"],
                        "Total Cost": plan["total_cost"],
                        "Estimated Time (ms)": plan[
                            "estimated_execution_time_ms"
                        ]
                    }
                )

            st.dataframe(
                pd.DataFrame(plan_rows),
                width="stretch",
                hide_index=True
            )

            best_plan = optimization["best_plan"]

            st.markdown(
                f"""
                <div class="best-plan">

                    <div class="best-plan-title">
                        🏆 Selected Best Plan
                    </div>

                    <div class="best-plan-text">
                        {best_plan['plan_name']}
                    </div>

                </div>
                """,
                unsafe_allow_html=True
            )

            st.write("")

            b1, b2 = st.columns(2)

            b1.metric(
                "Estimated Cost",
                f"{best_plan['total_cost']:,.3f}"
            )

            b2.metric(
                "Estimated Execution Time",
                f"{best_plan['estimated_execution_time_ms']} ms"
            )

            st.subheader(
                "Optimization Strategies"
            )

            for index, plan in enumerate(
                plans,
                start=1
            ):

                with st.expander(
                    f"Plan {index} — {plan['plan_name']}"
                ):

                    x1, x2, x3, x4 = st.columns(4)

                    x1.metric(
                        "CPU",
                        f"{plan['cpu_cost']:,.1f}"
                    )

                    x2.metric(
                        "I/O",
                        f"{plan['io_cost']:,.1f}"
                    )

                    x3.metric(
                        "Network",
                        f"{plan['network_cost']:,.1f}"
                    )

                    x4.metric(
                        "Total",
                        f"{plan['total_cost']:,.1f}"
                    )

            st.subheader(
                "Query Processing Pipeline"
            )

            st.markdown(
                """
                <div class="flow-box">

                    <span class="flow-step">
                        SQL Query
                    </span>

                    <span class="arrow">→</span>

                    <span class="flow-step">
                        Parser
                    </span>

                    <span class="arrow">→</span>

                    <span class="flow-step">
                        Distribution
                    </span>

                    <span class="arrow">→</span>

                    <span class="flow-step">
                        Cost Model
                    </span>

                    <span class="arrow">→</span>

                    <span class="flow-step">
                        Best Plan
                    </span>

                    <span class="arrow">→</span>

                    <span class="flow-step">
                        PostgreSQL
                    </span>

                </div>
                """,
                unsafe_allow_html=True
            )

        except Exception as error:

            st.error(
                "Optimization failed."
            )

            st.exception(error)

        finally:

            if engine:

                try:
                    engine.close()
                except Exception:
                    pass

# ============================================================
# TAB 3 - DISTRIBUTED EXECUTION
# ============================================================

with tabs[2]:

    st.subheader(
        "🚀 Actual Distributed Query Execution"
    )

    st.write(
        "Execute the analytical workload across "
        "Chennai, Mumbai and Delhi."
    )

    run_button = st.button(
        "▶ Run Distributed Query",
        type="primary",
        width="stretch"
    )

    if run_button:

        executor = None

        try:

            executor = DistributedQueryExecutor()

            with st.spinner(
                "Executing distributed query..."
            ):

                result = executor.execute()

            rows = result["rows"]
            timings = result["timings_ms"]
            counts = result["counts"]

            st.success(
                "Distributed query executed successfully."
            )

            st.subheader(
                "Execution Statistics"
            )

            e1, e2, e3, e4 = st.columns(4)

            e1.metric(
                "Filtered Orders",
                f"{counts['filtered_orders']:,}"
            )

            e2.metric(
                "Unique Products",
                f"{counts['unique_products']:,}"
            )

            e3.metric(
                "Products Returned",
                f"{counts['products_returned']:,}"
            )

            e4.metric(
                "Final Results",
                counts["final_rows"]
            )

            st.subheader(
                "Node Execution Time"
            )

            t1, t2, t3, t4 = st.columns(4)

            t1.metric(
                "Chennai",
                f"{timings['chennai']} ms"
            )

            t2.metric(
                "Mumbai",
                f"{timings['mumbai']} ms"
            )

            t3.metric(
                "Delhi",
                f"{timings['delhi']} ms"
            )

            t4.metric(
                "Total",
                f"{timings['total']} ms"
            )

            timing_df = pd.DataFrame(
                {
                    "Node": [
                        "Chennai",
                        "Mumbai",
                        "Delhi"
                    ],
                    "Execution Time (ms)": [
                        timings["chennai"],
                        timings["mumbai"],
                        timings["delhi"]
                    ]
                }
            )

            st.bar_chart(
                timing_df,
                x="Node",
                y="Execution Time (ms)"
            )

            st.subheader(
                "🏆 Top 20 Products by Revenue"
            )

            if rows:

                results_df = pd.DataFrame(rows)

                st.dataframe(
                    results_df,
                    width="stretch",
                    hide_index=True
                )

            else:

                st.warning(
                    "No matching results found."
                )

            st.subheader(
                "Distributed Execution Flow"
            )

            st.markdown(
                """
                <div class="flow-box">

                    <span class="flow-step">
                        Chennai
                    </span>

                    <span class="arrow">→</span>

                    <span class="flow-step">
                        Mumbai
                    </span>

                    <span class="arrow">→</span>

                    <span class="flow-step">
                        Delhi
                    </span>

                    <span class="arrow">→</span>

                    <span class="flow-step">
                        Distributed Join
                    </span>

                    <span class="arrow">→</span>

                    <span class="flow-step">
                        Top 20
                    </span>

                </div>
                """,
                unsafe_allow_html=True
            )

        except Exception as error:

            st.error(
                "Distributed execution failed."
            )

            st.exception(error)

        finally:

            if executor:

                try:
                    executor.close()
                except Exception:
                    pass

# ============================================================
# TAB 4 - PERFORMANCE
# ============================================================

with tabs[3]:

    st.subheader(
        "📊 Performance Evaluation"
    )

    st.write(
        "Controlled 10-run experiment comparing "
        "baseline and optimized execution."
    )

    # Your completed V2 experiment results

    baseline_avg = 62.201
    optimized_avg = 50.531

    baseline_median = 61.738
    optimized_median = 49.231

    improvement = 18.76
    median_improvement = 20.26

    baseline_transfer = 1.662
    optimized_transfer = 1.225

    transfer_reduction = 26.28

    # --------------------------------------------------------
    # KPI CARDS
    # --------------------------------------------------------

    p1, p2, p3, p4 = st.columns(4)

    p1.metric(
        "Baseline Average",
        f"{baseline_avg} ms"
    )

    p2.metric(
        "Optimized Average",
        f"{optimized_avg} ms"
    )

    p3.metric(
        "Average Improvement",
        f"{improvement}%"
    )

    p4.metric(
        "Payload Reduction",
        f"{transfer_reduction}%"
    )

    # --------------------------------------------------------
    # EXECUTION TIME
    # --------------------------------------------------------

    st.subheader(
        "Baseline vs Optimized Execution"
    )

    performance_df = pd.DataFrame(
        {
            "Strategy": [
                "Baseline",
                "Optimized"
            ],

            "Average Execution Time (ms)": [
                baseline_avg,
                optimized_avg
            ]
        }
    )

    st.bar_chart(
        performance_df,
        x="Strategy",
        y="Average Execution Time (ms)"
    )

    # --------------------------------------------------------
    # PERFORMANCE TABLE
    # --------------------------------------------------------

    comparison_df = pd.DataFrame(
        {
            "Metric": [
                "Average Execution Time",
                "Median Execution Time",
                "Estimated Row Payload",
                "Performance Improvement"
            ],

            "Baseline": [
                f"{baseline_avg} ms",
                f"{baseline_median} ms",
                f"{baseline_transfer} MB",
                "—"
            ],

            "Optimized": [
                f"{optimized_avg} ms",
                f"{optimized_median} ms",
                f"{optimized_transfer} MB",
                f"{improvement}%"
            ]
        }
    )

    st.dataframe(
        comparison_df,
        width="stretch",
        hide_index=True
    )

    # --------------------------------------------------------
    # RESULT
    # --------------------------------------------------------

    st.markdown(
        f"""
        <div class="best-plan">

            <div class="best-plan-title">
                🚀 Optimization Result
            </div>

            <div class="best-plan-text">

                Average execution time decreased from
                <b>{baseline_avg} ms</b> to
                <b>{optimized_avg} ms</b>.

                <br><br>

                Measured improvement:
                <b>{improvement}%</b>

                <br><br>

                Estimated row-payload reduction:
                <b>{transfer_reduction}%</b>

            </div>

        </div>
        """,
        unsafe_allow_html=True
    )

    st.caption(
        "The performance values shown here are from the controlled "
        "10-run experiment. Payload values are estimated row payloads, "
        "not direct wire-level network measurements."
    )

# ============================================================
# DATABASE HISTORY
# ============================================================

st.divider()

st.markdown(
    '<div class="section-title">🧾 Query Execution History</div>',
    unsafe_allow_html=True
)

history_connection = None

try:

    history_connection = get_connection(
        "dq_hyderabad"
    )

    history_query = """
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
    """

    history_df = pd.read_sql(
        history_query,
        history_connection
    )

    if not history_df.empty:

        history_df.columns = [
            "Query Type",
            "Execution Time (ms)",
            "Data (MB)",
            "Total Cost",
            "Optimized",
            "Execution Date"
        ]

        st.dataframe(
            history_df,
            width="stretch",
            hide_index=True
        )

    else:

        st.info(
            "No query execution history available."
        )

except Exception as error:

    st.info(
        "Query history will appear after execution "
        "statistics are stored in Hyderabad."
    )

finally:

    if history_connection:

        history_connection.close()

# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div style="
        text-align:center;
        color:#64748b;
        padding:20px;
    ">

        <b>DistriQuery-X</b><br>

        Intelligent Distributed Query Optimization System<br>

        PostgreSQL • Cost-Based Optimization • Distributed Execution

    </div>
    """,
    unsafe_allow_html=True
)z