from collections import defaultdict
from pathlib import Path
import unittest

from dfjsp_ga_ts_py.chrom import Chrom
from dfjsp_ga_ts_py.data import Data
from dfjsp_ga_ts_py.tabu_search import Move, TabuSearch
from dfjsp_ga_ts_py.utils import seed


class TestTabuSearch(unittest.TestCase):
    def _build_full_chrom(self, data: Data) -> Chrom:
        full_code = [job for job in range(data.job_count) for _ in range(data.operation_count[job])]
        machine_index = [[0 for _ in range(data.operation_count[job])] for job in range(data.job_count)]
        return Chrom(full_code, machine_index, data)

    def _assert_machine_chain_consistent(self, operation_arr, data: Data) -> None:
        machine_to_operations = defaultdict(list)
        for job in range(data.job_count):
            for operation_num in range(data.operation_count[job]):
                operation = operation_arr[job][operation_num]
                self.assertGreaterEqual(operation.machine_index, 0)
                machine = data.process_machine[job][operation_num][operation.machine_index]
                machine_to_operations[machine].append(operation)

        for operations in machine_to_operations.values():
            ordered = sorted(operations, key=lambda op: op.machine_location)
            self.assertEqual([op.machine_location for op in ordered], list(range(len(ordered))))
            for index, operation in enumerate(ordered):
                prev_operation = ordered[index - 1] if index > 0 else None
                next_operation = ordered[index + 1] if index < len(ordered) - 1 else None
                self.assertIs(operation.mp, prev_operation)
                self.assertIs(operation.ms, next_operation)

    def test_critical_path_blocks_are_machine_consistent(self) -> None:
        base_dir = Path(__file__).resolve().parents[1]
        data = Data(base_dir / "data" / "la01.txt", 3)
        seed(42)
        chrom = self._build_full_chrom(data)
        job_list = list(range(data.job_count))

        tabu_search = TabuSearch(10, chrom.operation_arr, job_list, data)
        blocks = tabu_search.critical_path(data)
        self.assertGreater(len(blocks), 0)
        for block in blocks:
            self.assertGreater(len(block), 0)
            machine = data.process_machine[block[0].job][block[0].operation_num][block[0].machine_index]
            for operation in block:
                current_machine = data.process_machine[operation.job][operation.operation_num][operation.machine_index]
                self.assertEqual(machine, current_machine)

    def test_feasible_move_and_single_move_keep_chain_consistent(self) -> None:
        base_dir = Path(__file__).resolve().parents[1]
        data = Data(base_dir / "data" / "la01.txt", 3)
        seed(42)
        chrom = self._build_full_chrom(data)
        job_list = list(range(data.job_count))

        tabu_search = TabuSearch(10, chrom.operation_arr, job_list, data)
        move_map = tabu_search.feasible_move(data)
        self.assertEqual(set(move_map.keys()), set(Move))
        self.assertEqual(sum(len(v) for v in move_map.values()), tabu_search.getMoveSize())

        chosen_move_type = None
        chosen_move = None
        for move_type, moves in move_map.items():
            if moves:
                chosen_move_type = move_type
                chosen_move = moves[0]
                break
        if chosen_move_type is None or chosen_move is None:
            self.skipTest("no feasible operation move generated for this instance")

        tabu_search.move(chosen_move_type, chosen_move)
        self._assert_machine_chain_consistent(chrom.operation_arr, data)


if __name__ == "__main__":
    unittest.main()
