from pathlib import Path
import unittest

from dfjsp_ga_ts_py.data import Data


class TestData(unittest.TestCase):
    def test_parse_la01(self) -> None:
        base_dir = Path(__file__).resolve().parents[1]
        data = Data(base_dir / "data" / "la01.txt", 3)
        self.assertEqual(data.job_count, 10)
        self.assertEqual(data.machine_count, 5)
        self.assertEqual(len(data.operation_count), 10)
        self.assertTrue(all(x == 5 for x in data.operation_count))
        self.assertEqual(data.total_operation, 50)
        self.assertEqual(len(data.process_time), 10)
        self.assertEqual(len(data.process_machine), 10)


if __name__ == "__main__":
    unittest.main()

