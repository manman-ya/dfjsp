from __future__ import annotations

from .data import Data
from .graph_factory import create_operation_arr


class Chrom:
    def __init__(self, code: list[int], machine_index_arr: list[list[int]], data: Data) -> None:
        from .decode import fitness_of_single_factory

        self.data = data
        self.operation_arr = create_operation_arr(data)
        self.code = code
        self.machine_index_arr = machine_index_arr
        self.gantt_graph_sequence: list[list[tuple[int, int]]] | None = None
        self.fitness = fitness_of_single_factory(self, code, machine_index_arr, data)
        self.operation_count_on_machine = [0 for _ in range(data.machine_count)]

    def set_gantt_graph_sequence(self, gantt_graph_sequence: list[list[tuple[int, int]]]) -> None:
        self.gantt_graph_sequence = gantt_graph_sequence

    def transfer_graph(self, data: Data) -> None:
        if self.gantt_graph_sequence is None:
            return
        for machine, operation_list in enumerate(self.gantt_graph_sequence):
            for i, (job, op_num) in enumerate(operation_list):
                operation = self.operation_arr[job][op_num]
                for machine_index, selected_machine in enumerate(data.process_machine[operation.job][operation.operation_num]):
                    if machine == selected_machine:
                        operation.machine_index = machine_index
                        break
                operation.machine_location = i
                if i == 0:
                    operation.mp = None
                    operation.ms = self.operation_arr[operation_list[i + 1][0]][operation_list[i + 1][1]] if len(operation_list) != 1 else None
                elif i == len(operation_list) - 1:
                    operation.mp = self.operation_arr[operation_list[i - 1][0]][operation_list[i - 1][1]]
                    operation.ms = None
                else:
                    operation.mp = self.operation_arr[operation_list[i - 1][0]][operation_list[i - 1][1]]
                    operation.ms = self.operation_arr[operation_list[i + 1][0]][operation_list[i + 1][1]]

    def transfer_code(self, job_list: list[int], data: Data) -> None:
        decoded_operation_index = [0 for _ in range(data.job_count)]
        operation_count = sum(data.operation_count[job] for job in job_list)
        decoded_count = 0
        while decoded_count < operation_count:
            progressed = False
            for job in job_list:
                if decoded_operation_index[job] >= data.operation_count[job]:
                    continue
                current_operation = self.operation_arr[job][decoded_operation_index[job]]
                if current_operation.mp is None:
                    self.code[decoded_count] = current_operation.job
                    decoded_operation_index[job] += 1
                    decoded_count += 1
                    progressed = True
                    continue
                mp = current_operation.mp
                if decoded_operation_index[mp.job] > mp.operation_num:
                    self.code[decoded_count] = current_operation.job
                    decoded_operation_index[job] += 1
                    decoded_count += 1
                    progressed = True
            if not progressed:
                raise RuntimeError(
                    "Chrom.transfer_code deadlock: no job decoded in one pass. "
                    "Likely machine-chain dependency corruption."
                )

    def clone(self) -> Chrom:
        cloned = Chrom.__new__(Chrom)
        cloned.data = self.data
        cloned.code = self.code.copy()
        cloned.machine_index_arr = [row.copy() for row in self.machine_index_arr]
        cloned.operation_arr = create_operation_arr(self.data)
        cloned.gantt_graph_sequence = None if self.gantt_graph_sequence is None else [
            [(job, op) for job, op in machine_ops] for machine_ops in self.gantt_graph_sequence
        ]
        cloned.fitness = self.fitness
        cloned.operation_count_on_machine = self.operation_count_on_machine.copy()
        if cloned.gantt_graph_sequence is not None:
            cloned.transfer_graph(self.data)
        return cloned
