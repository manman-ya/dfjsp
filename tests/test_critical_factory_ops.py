from pathlib import Path
import unittest

from dfjsp_ga_ts_py.data import Data
from dfjsp_ga_ts_py.ga import GA
from dfjsp_ga_ts_py.population import initialize_pop
from dfjsp_ga_ts_py.utils import seed


class TestCriticalFactoryOps(unittest.TestCase):
    def _make_sample(self):
        base_dir = Path(__file__).resolve().parents[1]
        data = Data(base_dir / "data" / "la01.txt", 3)
        seed(2026)
        fsg = initialize_pop(1, data)[0]
        return data, fsg

    def test_mutate_factory_moves_job_from_critical_factory(self) -> None:
        data, fsg = self._make_sample()
        fsg.factory_arr[0] = 0
        fsg.factory_arr[1] = 0
        critical_jobs_before = {i for i, x in enumerate(fsg.factory_arr) if x == 0}
        before = fsg.factory_arr.copy()

        GA.mutate_factory(fsg, data, critical_factory=0)

        changed = [i for i in range(len(before)) if before[i] != fsg.factory_arr[i]]
        self.assertEqual(len(changed), 1)
        self.assertIn(changed[0], critical_jobs_before)
        self.assertNotEqual(fsg.factory_arr[changed[0]], 0)

    def test_mutate_job_swaps_positions_of_critical_jobs(self) -> None:
        data, fsg = self._make_sample()
        fsg.factory_arr[0] = 0
        fsg.factory_arr[1] = 0
        fsg.factory_arr[2] = 0
        critical_jobs = {0, 1, 2}
        before = fsg.job_arr.copy()

        GA.mutate_job(fsg, data, critical_factory=0)

        changed_idx = [i for i in range(len(before)) if before[i] != fsg.job_arr[i]]
        self.assertEqual(len(changed_idx), 2)
        self.assertIn(before[changed_idx[0]], critical_jobs)
        self.assertIn(before[changed_idx[1]], critical_jobs)
        self.assertEqual(before[changed_idx[0]], fsg.job_arr[changed_idx[1]])
        self.assertEqual(before[changed_idx[1]], fsg.job_arr[changed_idx[0]])

    def test_mutate_machine_only_changes_critical_factory_jobs(self) -> None:
        data, fsg = self._make_sample()
        fsg.factory_arr[0] = 0
        fsg.factory_arr[1] = 0
        critical_jobs = {0, 1}
        before = [row.copy() for row in fsg.machine_index_arr]

        GA.mutate_machine(fsg, data, critical_factory=0)

        for job in range(data.job_count):
            if job not in critical_jobs:
                self.assertEqual(before[job], fsg.machine_index_arr[job])
            else:
                # Critical jobs may or may not change due to random operation machine availability.
                self.assertEqual(len(before[job]), len(fsg.machine_index_arr[job]))


if __name__ == "__main__":
    unittest.main()
