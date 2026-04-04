from __future__ import annotations

from pathlib import Path


class Data:
    def __init__(self, file_name: str | Path, factory_count: int) -> None:
        self.process_time: list[list[list[int]]] = []
        self.process_machine: list[list[list[int]]] = []
        self.job_count: int = 0
        self.machine_count: int = 0
        self.operation_count: list[int] = []
        self.total_operation: int = 0
        self.factory_count: int = factory_count
        self.machine_id_base_in_file: int = -1
        self.read_data(file_name)

    def read_data(self, file_name: str | Path) -> None:
        path = Path(file_name)
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not lines:
            raise ValueError(f"Empty data file: {path}")

        header = lines[0].split()
        if len(header) < 2:
            raise ValueError(f"Invalid header in {path}: {lines[0]}")
        self.job_count = int(header[0])
        self.machine_count = int(header[1])

        self.operation_count = [0 for _ in range(self.job_count)]
        self.process_time = [None for _ in range(self.job_count)]  # type: ignore[list-item]
        self.process_machine = [None for _ in range(self.job_count)]  # type: ignore[list-item]
        all_machine_ids: list[int] = []

        for i in range(self.job_count):
            raw = [int(x) for x in lines[i + 1].split()]
            op_count = raw[0]
            self.operation_count[i] = op_count
            self.total_operation += op_count
            self.process_machine[i] = [None for _ in range(op_count)]  # type: ignore[list-item]
            self.process_time[i] = [None for _ in range(op_count)]  # type: ignore[list-item]

            op_num = 0
            j = 1
            while j < len(raw):
                machine_count = raw[j]
                machines: list[int] = [0 for _ in range(machine_count)]
                times: list[int] = [0 for _ in range(machine_count)]
                for k in range(machine_count):
                    machine_id = raw[j + 2 * k + 1]
                    machines[k] = machine_id
                    all_machine_ids.append(machine_id)
                    times[k] = raw[j + 2 * k + 2]
                self.process_machine[i][op_num] = machines
                self.process_time[i][op_num] = times
                op_num += 1
                j += machine_count * 2 + 1

        if not all_machine_ids:
            raise ValueError(f"No machine id parsed from {path}")

        min_machine_id = min(all_machine_ids)
        max_machine_id = max(all_machine_ids)

        if min_machine_id == 0 and max_machine_id <= self.machine_count - 1:
            self.machine_id_base_in_file = 0
            return

        if min_machine_id >= 1 and max_machine_id <= self.machine_count:
            self.machine_id_base_in_file = 1
            for job in range(self.job_count):
                for operation in range(self.operation_count[job]):
                    self.process_machine[job][operation] = [
                        machine - 1 for machine in self.process_machine[job][operation]
                    ]
            return

        raise ValueError(
            f"Invalid machine ids in {path}: min={min_machine_id}, max={max_machine_id}, "
            f"machine_count={self.machine_count}"
        )
