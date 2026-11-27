class CostEstimator:
    """
    Cost estimation engine for DistriQuery-X.

    Estimates:
    - CPU cost
    - I/O cost
    - Network cost
    - Data transfer
    - Total cost
    - Execution time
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

    def estimate_cpu_cost(self):
        """
        CPU cost increases with dataset size and number of nodes.
        """

        return (
            self.dataset_size
            * self.selectivity
            * (1 + 0.15 * self.node_count)
        )

    def estimate_io_cost(self):
        """
        I/O cost based on records that must be scanned.
        """

        effective_records = (
            self.dataset_size * self.selectivity
        )

        return effective_records * 0.5

    def estimate_network_cost(self):
        """
        Network cost is based on data transferred
        between distributed nodes.
        """

        return (
            self.data_transfer_mb
            * (1 + 0.25 * self.node_count)
        )

    def estimate_total_cost(self):
        cpu_cost = self.estimate_cpu_cost()
        io_cost = self.estimate_io_cost()
        network_cost = self.estimate_network_cost()

        return cpu_cost + io_cost + network_cost

    def estimate_execution_time(self):
        """
        Converts estimated computational cost into
        an approximate execution time.
        """

        total_cost = self.estimate_total_cost()

        return (
            total_cost / 1000
        )

    def calculate(self):

        cpu = self.estimate_cpu_cost()
        io = self.estimate_io_cost()
        network = self.estimate_network_cost()
        total = self.estimate_total_cost()
        execution_time = self.estimate_execution_time()

        return {
            "dataset_size": self.dataset_size,
            "node_count": self.node_count,
            "selectivity": self.selectivity,
            "data_transfer_mb": self.data_transfer_mb,
            "cpu_cost": round(cpu, 3),
            "io_cost": round(io, 3),
            "network_cost": round(network, 3),
            "total_cost": round(total, 3),
            "estimated_execution_time_ms": round(
                execution_time,
                3
            )
        }


if __name__ == "__main__":

    estimator = CostEstimator(
        dataset_size=100000,
        node_count=3,
        selectivity=0.20,
        data_transfer_mb=250
    )

    result = estimator.calculate()

    print("\n========== DISTRIQUERY-X COST ESTIMATOR ==========\n")

    for key, value in result.items():
        print(f"{key:<30}: {value}")

    print("\n==================================================\n")