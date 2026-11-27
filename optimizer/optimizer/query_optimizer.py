from optimizer.cost_model.cost_estimator import CostEstimator


class QueryOptimizer:
    """
    Cost-based query optimizer for DistriQuery-X.

    Generates alternative distributed execution plans
    and selects the plan with the lowest estimated cost.
    """

    def __init__(
        self,
        dataset_size,
        node_count,
        selectivity=1.0,
        data_transfer_mb=0.0
    ):
        self.dataset_size = dataset_size
        self.node_count = node_count
        self.selectivity = selectivity
        self.data_transfer_mb = data_transfer_mb

    def estimate_plan(
        self,
        plan_name,
        selectivity,
        data_transfer_mb
    ):
        estimator = CostEstimator(
            dataset_size=self.dataset_size,
            node_count=self.node_count,
            selectivity=selectivity,
            data_transfer_mb=data_transfer_mb
        )

        result = estimator.calculate()

        result["plan_name"] = plan_name

        return result

    def generate_plans(self):

        plans = []

        # Plan 1: Normal distributed join
        plans.append(
            self.estimate_plan(
                plan_name="Normal Distributed Join",
                selectivity=self.selectivity,
                data_transfer_mb=self.data_transfer_mb
            )
        )

        # Plan 2: Selection pushdown
        plans.append(
            self.estimate_plan(
                plan_name="Selection Pushdown",
                selectivity=self.selectivity * 0.60,
                data_transfer_mb=self.data_transfer_mb * 0.50
            )
        )

        # Plan 3: Projection pushdown
        plans.append(
            self.estimate_plan(
                plan_name="Projection Pushdown",
                selectivity=self.selectivity * 0.80,
                data_transfer_mb=self.data_transfer_mb * 0.70
            )
        )

        # Plan 4: Combined optimization
        plans.append(
            self.estimate_plan(
                plan_name="Selection + Projection Pushdown",
                selectivity=self.selectivity * 0.45,
                data_transfer_mb=self.data_transfer_mb * 0.35
            )
        )

        return plans

    def select_best_plan(self, plans):

        best_plan = min(
            plans,
            key=lambda plan: plan["total_cost"]
        )

        return best_plan

    def optimize(self):

        plans = self.generate_plans()

        best_plan = self.select_best_plan(plans)

        return {
            "plans": plans,
            "best_plan": best_plan
        }


if __name__ == "__main__":

    optimizer = QueryOptimizer(
        dataset_size=100000,
        node_count=3,
        selectivity=0.20,
        data_transfer_mb=250
    )

    result = optimizer.optimize()

    print("\n========== DISTRIQUERY-X QUERY OPTIMIZER ==========\n")

    print("Generated Execution Plans:\n")

    for index, plan in enumerate(result["plans"], start=1):

        print(f"Plan {index}: {plan['plan_name']}")
        print(f"  CPU Cost       : {plan['cpu_cost']}")
        print(f"  I/O Cost       : {plan['io_cost']}")
        print(f"  Network Cost   : {plan['network_cost']}")
        print(f"  Total Cost     : {plan['total_cost']}")
        print(
            f"  Estimated Time : "
            f"{plan['estimated_execution_time_ms']} ms"
        )

        print()

    print("--------------------------------------------------")

    best = result["best_plan"]

    print("\n🏆 SELECTED BEST PLAN")
    print(f"Plan             : {best['plan_name']}")
    print(f"Total Cost       : {best['total_cost']}")
    print(
        f"Estimated Time   : "
        f"{best['estimated_execution_time_ms']} ms"
    )

    print("\n==================================================\n")