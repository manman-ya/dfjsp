from pathlib import Path
import unittest

from dfjsp_ga_ts_py.main import _resolve_profile_defaults, infer_paper_lb


class TestPaperProfile(unittest.TestCase):
    def test_infer_paper_lb_from_file_name(self) -> None:
        self.assertEqual(infer_paper_lb("data/la01.txt"), 413)
        self.assertEqual(infer_paper_lb(Path("data") / "la20.txt"), 756)
        self.assertIsNone(infer_paper_lb("data/unknown_instance.txt"))

    def test_paper_defaults(self) -> None:
        tabu_every, tabu_top_k, tabu_limit_max, pc, pm = _resolve_profile_defaults("paper", 40)
        self.assertEqual(tabu_every, 1)
        self.assertEqual(tabu_top_k, 40)
        self.assertEqual(tabu_limit_max, 4000)
        self.assertAlmostEqual(pc, 0.8)
        self.assertAlmostEqual(pm, 0.2)


if __name__ == "__main__":
    unittest.main()
