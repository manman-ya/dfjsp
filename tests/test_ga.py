from pathlib import Path
import unittest

from dfjsp_ga_ts_py.data import Data
from dfjsp_ga_ts_py.ga import GA
from dfjsp_ga_ts_py.population import initialize_pop
from dfjsp_ga_ts_py.utils import seed


class TestGA(unittest.TestCase):
    def _assert_fsg_valid(self, fsg, data: Data) -> None:
        self.assertIsNotNone(fsg.factory_arr)
        self.assertIsNotNone(fsg.job_arr)
        self.assertIsNotNone(fsg.machine_index_arr)
        self.assertEqual(len(fsg.factory_arr), data.job_count)
        self.assertEqual(len(fsg.job_arr), data.total_operation)
        self.assertEqual(len(fsg.machine_index_arr), data.job_count)

        for factory in fsg.factory_arr:
            self.assertGreaterEqual(factory, 0)
            self.assertLess(factory, data.factory_count)

        for job in range(data.job_count):
            count = sum(1 for x in fsg.job_arr if x == job)
            self.assertEqual(count, data.operation_count[job])

        for job in range(data.job_count):
            self.assertEqual(len(fsg.machine_index_arr[job]), data.operation_count[job])
            for operation in range(data.operation_count[job]):
                index = fsg.machine_index_arr[job][operation]
                self.assertGreaterEqual(index, 0)
                self.assertLess(index, len(data.process_machine[job][operation]))

    def test_cross_and_mutate_keep_structure_valid(self) -> None:
        base_dir = Path(__file__).resolve().parents[1]
        data = Data(base_dir / "data" / "la01.txt", 3)
        seed(123)

        pop = initialize_pop(8, data)
        next_pop = GA.cross_pop(pop, data)
        GA.mutate_pop(next_pop, data)

        for fsg in next_pop:
            self._assert_fsg_valid(fsg, data)

        GA.update_pop(pop, next_pop)
        for fsg in pop:
            self._assert_fsg_valid(fsg, data)


if __name__ == "__main__":
    unittest.main()
