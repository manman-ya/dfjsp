from pathlib import Path
import unittest

from dfjsp_ga_ts_py.data import Data
from dfjsp_ga_ts_py.ga import GA
from dfjsp_ga_ts_py.population import get_best, initialize_pop
from dfjsp_ga_ts_py.utils import seed


class TestIntegration(unittest.TestCase):
    def _run_once(self, file_name: str, seed_value: int) -> tuple[float, list[int], list[int], list[list[int]]]:
        base_dir = Path(__file__).resolve().parents[1]
        data = Data(base_dir / "data" / file_name, 3)

        seed(seed_value)
        pop = initialize_pop(6, data)
        global_best = get_best(pop).clone()

        old_tabu_limit = GA.TABU_LIMIT_MAX
        GA.TABU_LIMIT_MAX = 20
        try:
            best_not_change = 0
            termination_times = 1
            while best_not_change <= termination_times:
                next_pop = GA.cross_pop(pop, data)
                GA.mutate_pop(next_pop, data)
                GA.tabu_search_pop(pop, data)
                GA.update_pop(pop, next_pop)

                new_best = pop[0].clone()
                current_best = max(new_best.fitness_arr)
                best_value = max(global_best.fitness_arr)
                if current_best < best_value:
                    global_best = new_best
                    best_not_change = 0
                else:
                    best_not_change += 1
        finally:
            GA.TABU_LIMIT_MAX = old_tabu_limit

        return (
            max(global_best.fitness_arr),
            global_best.factory_arr.copy(),
            global_best.job_arr.copy(),
            [row.copy() for row in global_best.machine_index_arr],
        )

    def test_reproducible_with_fixed_seed(self) -> None:
        result_1 = self._run_once("la01.txt", seed_value=2026)
        result_2 = self._run_once("la01.txt", seed_value=2026)
        self.assertEqual(result_1, result_2)


if __name__ == "__main__":
    unittest.main()
