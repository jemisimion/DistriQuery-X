// =====================================================
// DISTRIQUERY-X
// Frontend JavaScript
// Connects the HTML dashboard to the Flask backend
// =====================================================

const API = "/api";
let performanceChart = null;

// -----------------------------------------------------
// 1. COMMON FUNCTIONS
// -----------------------------------------------------

async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API}${endpoint}`, {
        headers: {
            "Content-Type": "application/json"
        },
        ...options
    });

    let data;

    try {
        data = await response.json();
    } catch {
        throw new Error("The backend returned an invalid response.");
    }

    if (!response.ok) {
        throw new Error(data.error || `Request failed: ${response.status}`);
    }

    return data;
}

function escapeHTML(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function formatNumber(value, decimals = 2) {
    if (value === null || value === undefined || value === "") {
        return "--";
    }

    const number = Number(value);

    if (!Number.isFinite(number)) {
        return String(value);
    }

    return number.toLocaleString("en-IN", {
        minimumFractionDigits: 0,
        maximumFractionDigits: decimals
    });
}

function displayText(value) {
    if (value === null || value === undefined || value === "") {
        return "--";
    }

    if (Array.isArray(value)) {
        return value.join(", ");
    }

    if (typeof value === "object") {
        return Object.values(value).join(", ");
    }

    return String(value);
}

function findValue(object, possibleKeys) {
    if (!object || typeof object !== "object") {
        return undefined;
    }

    const keys = Object.keys(object);

    for (const wanted of possibleKeys) {
        const actual = keys.find(
            key => key.toLowerCase() === wanted.toLowerCase()
        );

        if (actual !== undefined && object[actual] !== null) {
            return object[actual];
        }
    }

    return undefined;
}

function setMessage(elementId, message, type = "") {
    const element = document.getElementById(elementId);

    if (!element) return;

    element.textContent = message;
    element.className = `message ${type}`.trim();
}


// -----------------------------------------------------
// 2. NAVIGATION
// -----------------------------------------------------

document.querySelectorAll(".nav-link").forEach(link => {
    link.addEventListener("click", () => {
        document.querySelectorAll(".nav-link").forEach(item => {
            item.classList.remove("active");
        });

        link.classList.add("active");
    });
});


// -----------------------------------------------------
// 3. DATABASE NODE STATUS
// -----------------------------------------------------

async function loadNodes() {
    const grid = document.getElementById("nodeGrid");

    grid.innerHTML = `
        <div class="loading">Checking PostgreSQL database nodes...</div>
    `;

    try {
        const data = await apiRequest("/nodes");

        document.getElementById("totalNodes").textContent =
            data.total ?? 4;

        document.getElementById("onlineNodes").textContent =
            data.online ?? 0;

        grid.innerHTML = "";

        data.nodes.forEach(node => {
            const isOnline = node.status === "Online";

            const card = document.createElement("div");
            card.className = "node-card";

            card.innerHTML = `
                <div class="node-top">
                    <div class="node-icon">
                        ${escapeHTML(node.region.substring(0, 2).toUpperCase())}
                    </div>

                    <span class="node-state ${isOnline ? "" : "offline"}">
                        ${isOnline ? "ONLINE" : "OFFLINE"}
                    </span>
                </div>

                <h4>${escapeHTML(node.region)} Node</h4>
                <p>${escapeHTML(node.database)}</p>
            `;

            grid.appendChild(card);
        });

    } catch (error) {
        grid.innerHTML = `
            <div class="message error">
                ${escapeHTML(error.message)}
            </div>
        `;
    }
}

document.getElementById("refreshNodes")
    .addEventListener("click", loadNodes);


// -----------------------------------------------------
// 4. DISTRIBUTED TABLE-TO-NODE MAPPING
// -----------------------------------------------------

const TABLE_NODE_MAP = {
    customers: "dq_chennai",
    orders: "dq_chennai",

    products: "dq_mumbai",
    sellers: "dq_mumbai",
    inventory: "dq_mumbai",

    reviews: "dq_delhi",
    payments: "dq_delhi",
    delivery: "dq_delhi",

    regional_sales: "dq_hyderabad",
    product_analytics: "dq_hyderabad",
    query_execution_stats: "dq_hyderabad",
    query_plan_history: "dq_hyderabad"
};

function collectNodeMappings(value, mapping = {}) {
    if (Array.isArray(value)) {
        value.forEach(item => collectNodeMappings(item, mapping));
        return mapping;
    }

    if (!value || typeof value !== "object") {
        return mapping;
    }

    for (const [key, item] of Object.entries(value)) {
        const normalizedKey = key.toLowerCase();

        // Format: {"orders": "dq_chennai"}
        if (
            typeof item === "string" &&
            item.toLowerCase().startsWith("dq_")
        ) {
            mapping[normalizedKey] = item;
        }

        // Format: {"dq_chennai": ["orders", "customers"]}
        else if (
            normalizedKey.startsWith("dq_") &&
            Array.isArray(item)
        ) {
            item.forEach(table => {
                mapping[String(table).toLowerCase()] = key;
            });
        }

        // Format: {"table": "orders", "node": "dq_chennai"}
        else if (item && typeof item === "object") {
            const table = findValue(item, [
                "table",
                "table_name"
            ]);

            const node = findValue(item, [
                "node",
                "node_name",
                "database",
                "database_name"
            ]);

            if (table && node) {
                mapping[String(table).toLowerCase()] = node;
            }

            collectNodeMappings(item, mapping);
        }
    }

    return mapping;
}


// -----------------------------------------------------
// 5. QUERY ANALYSIS
// -----------------------------------------------------

document.getElementById("analyzeBtn")
    .addEventListener("click", analyzeQuery);

async function analyzeQuery() {
    const query = document.getElementById("sqlQuery").value.trim();
    const button = document.getElementById("analyzeBtn");
    const results = document.getElementById("analysisResults");

    if (!query) {
        setMessage(
            "analyzeMessage",
            "Please enter an SQL query.",
            "error"
        );
        return;
    }

    button.disabled = true;
    button.textContent = "Analyzing...";

    setMessage(
        "analyzeMessage",
        "Parsing SQL and identifying distributed database nodes..."
    );

    results.classList.add("hidden");

    try {
        const data = await apiRequest("/analyze", {
            method: "POST",
            body: JSON.stringify({ query })
        });

        renderAnalysisResults(data);
        renderOptimizationPlans(data.plans);

        results.classList.remove("hidden");

        setMessage(
            "analyzeMessage",
            "Query analysis completed successfully.",
            "success"
        );

        results.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

    } catch (error) {
        setMessage(
            "analyzeMessage",
            error.message,
            "error"
        );

        document.getElementById("planResults").innerHTML = `
            <div class="message error">
                ${escapeHTML(error.message)}
            </div>
        `;

    } finally {
        button.disabled = false;
        button.textContent = "Analyze Query →";
    }
}


// -----------------------------------------------------
// 6. READABLE QUERY ANALYSIS RESULTS
// -----------------------------------------------------

function renderAnalysisResults(data) {
    const parsed = data.parsed_query || {};
    const distribution = data.distribution || {};

    const tables = Array.isArray(parsed.tables)
        ? parsed.tables
        : [];

    const joins = Array.isArray(parsed.joins)
        ? parsed.joins
        : [];

    const mapping = {
        ...TABLE_NODE_MAP,
        ...collectNodeMappings(distribution)
    };

    const uniqueNodes = [
        ...new Set(
            tables
                .map(table => mapping[String(table).toLowerCase()])
                .filter(Boolean)
        )
    ];

    // QUERY STRUCTURE
    document.getElementById("parsedOutput").innerHTML = `
        <div class="analysis-heading">
            <div>
                <h3>SQL Query Structure</h3>
                <p>Information extracted by the query parser</p>
            </div>

            <span class="result-pill">PARSED SUCCESSFULLY</span>
        </div>

        <div class="analysis-stat-grid">
            <div class="analysis-stat">
                <span>Tables Identified</span>
                <strong>${tables.length}</strong>
            </div>

            <div class="analysis-stat">
                <span>Joins Identified</span>
                <strong>${joins.length}</strong>
            </div>

            <div class="analysis-stat">
                <span>Database Nodes</span>
                <strong>${uniqueNodes.length}</strong>
            </div>

            <div class="analysis-stat">
                <span>Result Limit</span>
                <strong>${escapeHTML(displayText(parsed.limit))}</strong>
            </div>
        </div>

        <div class="analysis-detail">
            <h4>Tables Identified</h4>

            <div class="tag-container">
                ${
                    tables.length
                        ? tables.map(table => `
                            <span class="data-tag">
                                ${escapeHTML(table)}
                            </span>
                        `).join("")
                        : `<span class="muted-text">No tables identified.</span>`
                }
            </div>
        </div>

        <div class="analysis-detail">
            <h4>Join Conditions</h4>

            ${
                joins.length
                    ? joins.map((join, index) => `
                        <div class="join-item">
                            <span class="join-number">${index + 1}</span>

                            <div>
                                <strong>
                                    ${escapeHTML(join.table || "Joined table")}
                                </strong>

                                <p>
                                    ${escapeHTML(
                                        join.condition || "Join condition unavailable"
                                    )}
                                </p>
                            </div>
                        </div>
                    `).join("")
                    : `<p class="muted-text">No joins identified.</p>`
            }
        </div>

        <div class="analysis-detail">
            <h4>Filter Condition</h4>

            <div class="detail-code">
                ${escapeHTML(displayText(parsed.where))}
            </div>
        </div>

        <div class="analysis-detail">
            <h4>Grouping and Sorting</h4>

            <div class="detail-row">
                <span>GROUP BY</span>
                <strong>${escapeHTML(displayText(parsed.group_by))}</strong>
            </div>

            <div class="detail-row">
                <span>ORDER BY</span>
                <strong>${escapeHTML(displayText(parsed.order_by))}</strong>
            </div>
        </div>
    `;

    // DISTRIBUTED NODE MAPPING
    const nodeColors = {
        dq_chennai: "node-chennai",
        dq_mumbai: "node-mumbai",
        dq_delhi: "node-delhi",
        dq_hyderabad: "node-hyderabad"
    };

    document.getElementById("distributionOutput").innerHTML = `
        <div class="analysis-heading distribution-heading">
            <div>
                <h3>Distributed Database Mapping</h3>
                <p>Database node responsible for each table</p>
            </div>

            <span class="result-pill">
                ${uniqueNodes.length} NODES USED
            </span>
        </div>

        <div class="mapping-table">
            <div class="mapping-header">
                <span>TABLE NAME</span>
                <span>DATABASE NODE</span>
            </div>

            ${
                tables.map(table => {
                    const node =
                        mapping[String(table).toLowerCase()] || "Unknown";

                    return `
                        <div class="mapping-row">
                            <strong>${escapeHTML(table)}</strong>

                            <span class="node-chip ${nodeColors[node] || ""}">
                                ${escapeHTML(node)}
                            </span>
                        </div>
                    `;
                }).join("")
            }
        </div>

        <div class="node-summary">
            ${
                uniqueNodes.map(node => `
                    <div class="node-summary-card">
                        <span class="status-dot"></span>
                        <strong>${escapeHTML(node)}</strong>
                        <small>Participating node</small>
                    </div>
                `).join("")
            }
        </div>
    `;
}


// -----------------------------------------------------
// 7. OPTIMIZATION PLAN DISPLAY
// -----------------------------------------------------

function getPlans(rawPlans) {
    if (Array.isArray(rawPlans)) {
        return rawPlans;
    }

    if (!rawPlans || typeof rawPlans !== "object") {
        return [];
    }

    const possibleArrayKeys = [
        "plans",
        "execution_plans",
        "optimization_plans",
        "results"
    ];

    for (const key of possibleArrayKeys) {
        if (Array.isArray(rawPlans[key])) {
            return rawPlans[key];
        }
    }

    // Some optimizers return an object whose keys are plan names.
    const ignoredKeys = [
        "best_plan",
        "selected_plan",
        "summary",
        "message"
    ];

    return Object.entries(rawPlans)
        .filter(([key, value]) =>
            !ignoredKeys.includes(key.toLowerCase()) &&
            value &&
            typeof value === "object" &&
            !Array.isArray(value)
        )
        .map(([key, value]) => ({
            plan_name: key,
            ...value
        }));
}

function renderPlanMetric(label, value, suffix = "") {
    if (value === undefined || value === null) {
        return "";
    }

    return `
        <div class="plan-metric">
            <span>${escapeHTML(label)}</span>
            <strong>
                ${escapeHTML(formatNumber(value))}${suffix}
            </strong>
        </div>
    `;
}

function renderOptimizationPlans(rawPlans) {
    const container = document.getElementById("planResults");
    const plans = getPlans(rawPlans);

    if (!plans.length) {
        container.innerHTML = `
            <div class="empty-state">
                <p>No optimization plans were returned by the backend.</p>
            </div>
        `;
        return;
    }

    const costValues = plans.map(plan =>
        Number(findValue(plan, [
            "total_cost",
            "estimated_cost",
            "cost"
        ]))
    ).filter(Number.isFinite);

    const lowestCost = costValues.length
        ? Math.min(...costValues)
        : null;

    container.innerHTML = `
        <div class="plan-intro">
            <p>
                Compare the four query execution strategies generated
                by the DistriQuery-X optimizer.
            </p>
        </div>

        <div class="plan-grid">
            ${
                plans.map((plan, index) => {
                    const name = findValue(plan, [
                        "plan_name",
                        "name",
                        "strategy",
                        "plan"
                    ]) || `Execution Plan ${index + 1}`;

                    const cpu = findValue(plan, [
                        "cpu_cost",
                        "cpu"
                    ]);

                    const io = findValue(plan, [
                        "io_cost",
                        "io"
                    ]);

                    const network = findValue(plan, [
                        "network_cost",
                        "network"
                    ]);

                    const cost = findValue(plan, [
                        "total_cost",
                        "estimated_cost",
                        "cost"
                    ]);

                    const time = findValue(plan, [
                        "estimated_execution_time_ms",
                        "estimated_time_ms",
                        "execution_time_ms"
                    ]);

                    const explicitlySelected = findValue(plan, [
                        "selected",
                        "is_best",
                        "best"
                    ]) === true;

                    const isBest =
                        explicitlySelected ||
                        (
                            lowestCost !== null &&
                            Number.isFinite(Number(cost)) &&
                            Number(cost) === lowestCost
                        );

                    return `
                        <div class="plan-card ${isBest ? "best" : ""}">

                            ${
                                isBest
                                    ? `<span class="best-label">★ LOWEST ESTIMATED COST</span>`
                                    : `<span class="plan-number">PLAN ${index + 1}</span>`
                            }

                            <h4>${escapeHTML(name)}</h4>

                            ${renderPlanMetric("CPU Cost", cpu)}
                            ${renderPlanMetric("I/O Cost", io)}
                            ${renderPlanMetric("Network Cost", network)}
                            ${renderPlanMetric("Total Cost", cost)}
                            ${renderPlanMetric("Estimated Time", time, " ms")}

                        </div>
                    `;
                }).join("")
            }
        </div>
    `;
}


// -----------------------------------------------------
// 8. DISTRIBUTED QUERY EXECUTION
// -----------------------------------------------------

document.getElementById("executeBtn")
    .addEventListener("click", executeDistributedQuery);

async function executeDistributedQuery() {
    const button = document.getElementById("executeBtn");
    const results = document.getElementById("executionResults");

    button.disabled = true;
    button.textContent = "Executing...";

    setMessage(
        "executionMessage",
        "Executing the distributed query across database nodes..."
    );

    results.classList.add("hidden");

    try {
        const data = await apiRequest("/execute", {
            method: "POST",
            body: JSON.stringify({})
        });

        renderExecutionResults(data);

        results.classList.remove("hidden");

        setMessage(
            "executionMessage",
            "Distributed query execution completed.",
            "success"
        );

        results.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

    } catch (error) {
        setMessage(
            "executionMessage",
            error.message,
            "error"
        );

    } finally {
        button.disabled = false;
        button.textContent = "▶ Execute Query";
    }
}

function renderExecutionResults(data) {
    const rows = data.rows || data.results || [];
    const timings = data.timings_ms || {};
    const counts = data.counts || {};

    const statistics = [
        ["Filtered Orders", counts.filtered_orders],
        ["Unique Products", counts.unique_products],
        ["Products Returned", counts.products_returned],
        ["Total Execution Time", timings.total]
    ];

    document.getElementById("executionStats").innerHTML =
        statistics.map(([label, value]) => `
            <div class="execution-stat">
                <span>${escapeHTML(label)}</span>

                <strong>
                    ${
                        value === undefined
                            ? "--"
                            : escapeHTML(formatNumber(value))
                    }
                    ${label === "Total Execution Time" && value !== undefined
                        ? " ms"
                        : ""
                    }
                </strong>
            </div>
        `).join("");

    const tableBody = document.getElementById("productRows");

    if (!Array.isArray(rows) || rows.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="4">No product rows were returned.</td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = rows.map(row => {
        const name = findValue(row, [
            "product_name",
            "name"
        ]) ?? "--";

        const revenue = findValue(row, [
            "revenue",
            "total_revenue"
        ]);

        const rating = findValue(row, [
            "avg_rating",
            "average_rating",
            "rating"
        ]);

        const stock = findValue(row, [
            "available_stock",
            "stock_quantity",
            "stock"
        ]);

        return `
            <tr>
                <td>${escapeHTML(name)}</td>
                <td>₹${escapeHTML(formatNumber(revenue))}</td>
                <td>${escapeHTML(formatNumber(rating))}</td>
                <td>${escapeHTML(formatNumber(stock, 0))}</td>
            </tr>
        `;
    }).join("");
}


// -----------------------------------------------------
// 9. PERFORMANCE ANALYTICS
// -----------------------------------------------------

async function loadPerformance() {
    try {
        const data = await apiRequest("/performance");
        const experiment = data.experiment;

        document.getElementById("improvement").textContent =
            `${experiment.average_improvement_percent}%`;

        document.getElementById("dataReduction").textContent =
            `${experiment.data_reduction_percent}%`;

        document.getElementById("baselineTime").textContent =
            `${experiment.baseline_average_ms} ms`;

        document.getElementById("optimizedTime").textContent =
            `${experiment.optimized_average_ms} ms`;

        document.getElementById("medianImprovement").textContent =
            `${experiment.median_improvement_percent}%`;

        const saved =
            Number(experiment.baseline_data_mb) -
            Number(experiment.optimized_data_mb);

        document.getElementById("dataSaved").textContent =
            `${saved.toFixed(3)} MB`;

        renderPerformanceChart(experiment);
        renderHistory(data.history || []);

    } catch (error) {
        console.error("Performance loading error:", error);

        document.getElementById("historyRows").innerHTML = `
            <tr>
                <td colspan="5">
                    Could not load performance history.
                </td>
            </tr>
        `;
    }
}


// -----------------------------------------------------
// 10. PERFORMANCE CHART
// -----------------------------------------------------

function renderPerformanceChart(experiment) {
    const canvas = document.getElementById("performanceChart");

    if (!canvas) return;

    if (typeof Chart === "undefined") {
        canvas.parentElement.innerHTML = `
            <p class="message error">
                Chart library could not be loaded. Check your internet connection.
            </p>
        `;
        return;
    }

    if (performanceChart) {
        performanceChart.destroy();
    }

    const baselineRuns = experiment.baseline_runs || [];
    const optimizedRuns = experiment.optimized_runs || [];

    const labels = baselineRuns.map(
        (_, index) => `Run ${index + 1}`
    );

    performanceChart = new Chart(canvas, {
        type: "line",

        data: {
            labels,

            datasets: [
                {
                    label: "Baseline Execution Time",
                    data: baselineRuns,
                    borderColor: "#315efb",
                    backgroundColor: "rgba(49, 94, 251, 0.10)",
                    borderWidth: 3,
                    pointRadius: 4,
                    tension: 0.3,
                    fill: false
                },
                {
                    label: "Optimized Execution Time",
                    data: optimizedRuns,
                    borderColor: "#12a878",
                    backgroundColor: "rgba(18, 168, 120, 0.10)",
                    borderWidth: 3,
                    pointRadius: 4,
                    tension: 0.3,
                    fill: false
                }
            ]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    position: "top",
                    labels: {
                        font: {
                            size: 13
                        },
                        padding: 20
                    }
                }
            },

            scales: {
                x: {
                    title: {
                        display: true,
                        text: "Experiment Run",
                        font: { size: 13 }
                    }
                },

                y: {
                    beginAtZero: false,
                    title: {
                        display: true,
                        text: "Execution Time (ms)",
                        font: { size: 13 }
                    }
                }
            }
        }
    });
}


// -----------------------------------------------------
// 11. QUERY EXECUTION HISTORY
// -----------------------------------------------------

function renderHistory(history) {
    const body = document.getElementById("historyRows");

    if (!Array.isArray(history) || history.length === 0) {
        body.innerHTML = `
            <tr>
                <td colspan="5">No execution history available.</td>
            </tr>
        `;
        return;
    }

    body.innerHTML = history.map(record => `
        <tr>
            <td>${escapeHTML(record.query_type)}</td>

            <td>
                ${escapeHTML(formatNumber(record.execution_time_ms))} ms
            </td>

            <td>
                ${escapeHTML(formatNumber(record.data_transferred_mb))} MB
            </td>

            <td>
                ${escapeHTML(formatNumber(record.total_cost))}
            </td>

            <td class="${
                record.optimization_applied
                    ? "optimized-yes"
                    : "optimized-no"
            }">
                ${record.optimization_applied ? "Yes" : "No"}
            </td>
        </tr>
    `).join("");
}


// -----------------------------------------------------
// 12. INITIAL DASHBOARD LOAD
// -----------------------------------------------------

async function initializeDashboard() {
    await Promise.all([
        loadNodes(),
        loadPerformance()
    ]);
}

document.addEventListener(
    "DOMContentLoaded",
    initializeDashboard
);