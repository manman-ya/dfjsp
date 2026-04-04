from pathlib import Path
import unittest

from dfjsp_ga_ts_py.chrom import Chrom
from dfjsp_ga_ts_py.data import Data
from dfjsp_ga_ts_py.decode import decode_of_single_factory
from dfjsp_ga_ts_py.fsg import FSG
from dfjsp_ga_ts_py.utils import seed


class TestDecode(unittest.TestCase):
    def test_decode_runs(self) -> None:
        base_dir = Path(__file__).resolve().parents[1]
        data = Data(base_dir / "data" / "la01.txt", 3)
        seed(42)
        fsg = FSG(data)
        self.assertEqual(len(fsg.job_arr), data.total_operation)
        full_code = [job for job in range(data.job_count) for _ in range(data.operation_count[job])]
        machine_index = [[0 for _ in range(data.operation_count[job])] for job in range(data.job_count)]
        chrom = Chrom(full_code, machine_index, data)
        fitness = decode_of_single_factory(full_code, data)
        self.assertGreater(fitness, 0)
        self.assertGreater(chrom.fitness, 0)


if __name__ == "__main__":
    unittest.main()
