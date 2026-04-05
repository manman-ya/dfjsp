from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dfjsp_ga_ts_py.data import Data
from dfjsp_ga_ts_py.ga import GA
from dfjsp_ga_ts_py.population import get_best, initialize_pop
from dfjsp_ga_ts_py.utils import seed


LA_METADATA: dict[str, dict[str, int]] = {
    "la01": {"jobs": 10, "machines": 5, "lb": 413, "ub2": 413, "ub3": 413, "ub4": 413},
    "la02": {"jobs": 10, "machines": 5, "lb": 394, "ub2": 394, "ub3": 394, "ub4": 394},
    "la03": {"jobs": 10, "machines": 5, "lb": 349, "ub2": 349, "ub3": 349, "ub4": 349},
    "la04": {"jobs": 10, "machines": 5, "lb": 369, "ub2": 369, "ub3": 369, "ub4": 369},
    "la05": {"jobs": 10, "machines": 5, "lb": 380, "ub2": 380, "ub3": 380, "ub4": 380},
    "la06": {"jobs": 15, "machines": 5, "lb": 413, "ub2": 424, "ub3": 413, "ub4": 413},
    "la07": {"jobs": 15, "machines": 5, "lb": 376, "ub2": 390, "ub3": 376, "ub4": 376},
    "la08": {"jobs": 15, "machines": 5, "lb": 369, "ub2": 397, "ub3": 369, "ub4": 369},
    "la09": {"jobs": 15, "machines": 5, "lb": 382, "ub2": 444, "ub3": 382, "ub4": 382},
    "la10": {"jobs": 15, "machines": 5, "lb": 443, "ub2": 443, "ub3": 443, "ub4": 443},
    "la11": {"jobs": 20, "machines": 5, "lb": 413, "ub2": 541, "ub3": 413, "ub4": 413},
    "la12": {"jobs": 20, "machines": 5, "lb": 408, "ub2": 474, "ub3": 408, "ub4": 408},
    "la13": {"jobs": 20, "machines": 5, "lb": 382, "ub2": 529, "ub3": 395, "ub4": 382},
    "la14": {"jobs": 20, "machines": 5, "lb": 443, "ub2": 542, "ub3": 443, "ub4": 443},
    "la15": {"jobs": 20, "machines": 5, "lb": 378, "ub2": 554, "ub3": 417, "ub4": 378},
    "la16": {"jobs": 10, "machines": 10, "lb": 717, "ub2": 717, "ub3": 717, "ub4": 717},
    "la17": {"jobs": 10, "machines": 10, "lb": 646, "ub2": 646, "ub3": 646, "ub4": 646},
    "la18": {"jobs": 10, "machines": 10, "lb": 663, "ub2": 663, "ub3": 663, "ub4": 663},
    "la19": {"jobs": 10, "machines": 10, "lb": 617, "ub2": 617, "ub3": 617, "ub4": 617},
    "la20": {"jobs": 10, "machines": 10, "lb": 756, "ub2": 756, "ub3": 756, "ub4": 756},
}

VERBOSE = True


def log(message: str) -> None:
    if VERBOSE:
        print(message, flush=True)


@dataclass
class RunConfig:
    pop_size: int
    pc: float
    pm: float
    max_iter: int
    tabu_limit_max: int
    tabu_every: int
    tabu_top_k: int | None


def manifest_rows_default() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for instance in sorted(LA_METADATA.keys()):
        meta = LA_METADATA[instance]
        rows.append(
            {
                "instance": instance,
                "size": f"{meta['jobs']}x{meta['machines']}",
                "jobs": meta["jobs"],
                "machines": meta["machines"],
                "lb": meta["lb"],
                "ub_2f": meta["ub2"],
                "ub_3f": meta["ub3"],
                "ub_4f": meta["ub4"],
            }
        )
    return rows


def write_csv(rows: list[dict[str, Any]], out_path: Path) -> None:
    if not rows:
        return
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def load_manifest(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        rows = manifest_rows_default()
        write_csv(rows, path)
        return rows

    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(
                {
                    "instance": row["instance"].strip().lower(),
                    "size": row["size"].strip(),
                    "jobs": int(row["jobs"]),
                    "machines": int(row["machines"]),
                    "lb": int(row["lb"]),
                    "ub_2f": int(row["ub_2f"]),
                    "ub_3f": int(row["ub_3f"]),
                    "ub_4f": int(row["ub_4f"]),
                }
            )
    return rows


def read_runs_csv(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(
                {
                    "factory_count": int(row["factory_count"]),
                    "instance": row["instance"],
                    "run_idx": int(row["run_idx"]),
                    "seed": int(row["seed"]),
                    "best_fitness": float(row["best_fitness"]),
                    "elapsed_s": float(row["elapsed_s"]),
                    "iterations": int(row["iterations"]),
                    "lb": float(row["lb"]),
                    "ub": float(row["ub"]),
                    "size": row["size"],
                }
            )
    return rows


def append_run_row(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists()
    with path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "factory_count",
                "instance",
                "run_idx",
                "seed",
                "best_fitness",
                "elapsed_s",
                "iterations",
                "lb",
                "ub",
                "size",
            ],
        )
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def run_single(
    data_file: Path,
    factory_count: int,
    seed_value: int,
    config: RunConfig,
    target_lb: float | None,
) -> dict[str, Any]:
    data = Data(data_file, factory_count)

    old_cross = GA.CROSS_PROBABLY
    old_mutate = GA.MUTATE_PROBABLY
    old_tabu_limit = GA.TABU_LIMIT_MAX
    try:
        seed(seed_value)
        GA.CROSS_PROBABLY = config.pc
        GA.MUTATE_PROBABLY = config.pm
        GA.TABU_LIMIT_MAX = config.tabu_limit_max

        pop = initialize_pop(config.pop_size, data)
        global_best = get_best(pop).clone()

        start = time.time()
        completed_iter = 0
        for gen in range(1, config.max_iter + 1):
            next_pop = GA.cross_pop(pop, data)
            GA.mutate_pop(next_pop, data)
            if config.tabu_every > 0 and gen % config.tabu_every == 0:
                GA.tabu_search_pop(pop, data, max_individuals=config.tabu_top_k)
            GA.update_pop(pop, next_pop)

            new_best = pop[0].clone()
            if max(new_best.fitness_arr) < max(global_best.fitness_arr):
                global_best = new_best

            completed_iter = gen
            current_best = float(max(global_best.fitness_arr))
            if target_lb is not None and current_best <= target_lb:
                break
        elapsed = time.time() - start
    finally:
        GA.CROSS_PROBABLY = old_cross
        GA.MUTATE_PROBABLY = old_mutate
        GA.TABU_LIMIT_MAX = old_tabu_limit

    return {
        "best_fitness": float(max(global_best.fitness_arr)),
        "elapsed_s": float(elapsed),
        "iterations": int(completed_iter),
    }


def summarize_rows(run_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, str], list[dict[str, Any]]] = {}
    for row in run_rows:
        key = (int(row["factory_count"]), str(row["instance"]))
        grouped.setdefault(key, []).append(row)

    summary_rows: list[dict[str, Any]] = []
    for (factory_count, instance), rows in sorted(grouped.items(), key=lambda x: (x[0][0], x[0][1])):
        best_values = [float(x["best_fitness"]) for x in rows]
        elapsed_values = [float(x["elapsed_s"]) for x in rows]
        lb = float(rows[0]["lb"])
        ub = float(rows[0]["ub"])
        reached_lb = sum(1 for v in best_values if v <= lb)
        summary_rows.append(
            {
                "factory_count": factory_count,
                "instance": instance,
                "size": rows[0]["size"],
                "runs_done": len(rows),
                "best": min(best_values),
                "mav": mean(best_values),
                "std": pstdev(best_values) if len(best_values) > 1 else 0.0,
                "tav_s": mean(elapsed_values),
                "lb": lb,
                "ub": ub,
                "best_minus_lb": min(best_values) - lb,
                "lb_hit_rate": reached_lb / len(rows),
            }
        )
    return summary_rows


def ub_for_factory(meta: dict[str, Any], factory_count: int) -> int:
    if factory_count == 2:
        return int(meta["ub_2f"])
    if factory_count == 3:
        return int(meta["ub_3f"])
    return int(meta["ub_4f"])


def render_markdown_table(rows: list[dict[str, Any]], title: str) -> str:
    lines = [f"# {title}", "", "| instance | size | UB(LB) | Best | Mav | Tav(s) | runs | status |", "|---|---|---|---:|---:|---:|---:|---|"]
    for row in rows:
        ub_lb = f"{int(row['ub'])}({int(row['lb'])})"
        status = "reached_lb" if float(row["best"]) <= float(row["lb"]) else "above_lb"
        lines.append(
            f"| {row['instance']} | {row['size']} | {ub_lb} | "
            f"{float(row['best']):.3f} | {float(row['mav']):.3f} | {float(row['tav_s']):.3f} | "
            f"{int(row['runs_done'])} | {status} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_tables(summary_rows: list[dict[str, Any]], out_dir: Path) -> None:
    table_map = {
        2: ("table5_la01_la20_reproduced", "Table 5 (LA01-LA20, 2 factories)"),
        3: ("table6_la01_la20_reproduced", "Table 6 (LA01-LA20, 3 factories)"),
        4: ("table7_la01_la20_reproduced", "Table 7 (LA01-LA20, 4 factories)"),
    }
    for factory_count, (prefix, title) in table_map.items():
        rows = [x for x in summary_rows if int(x["factory_count"]) == factory_count]
        if not rows:
            continue
        rows.sort(key=lambda x: x["instance"])
        write_csv(rows, out_dir / f"{prefix}.csv")
        (out_dir / f"{prefix}.md").write_text(render_markdown_table(rows, title), encoding="utf-8")


def write_comparison_report(summary_rows: list[dict[str, Any]], out_path: Path) -> None:
    lines = ["# Paper Comparison Report (LA01-LA20)", ""]
    for factory_count in [2, 3, 4]:
        rows = [x for x in summary_rows if int(x["factory_count"]) == factory_count]
        if not rows:
            continue
        reached_lb = sum(1 for x in rows if float(x["best"]) <= float(x["lb"]))
        avg_gap = mean(float(x["best_minus_lb"]) for x in rows)
        lines.append(f"## Factory={factory_count}")
        lines.append(f"- instances: {len(rows)}")
        lines.append(f"- reached LB count: {reached_lb}")
        lines.append(f"- average(best-lb): {avg_gap:.3f}")
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_progress_artifacts(
    run_rows: list[dict[str, Any]],
    total_tasks: int,
    completed: int,
    out_dir: Path,
    tail: deque[dict[str, Any]],
) -> None:
    summary_rows = summarize_rows(run_rows)
    write_csv(summary_rows, out_dir / "progress_snapshot.csv")
    write_csv(list(tail), out_dir / "progress_tail.csv")
    status = {
        "completed_tasks": completed,
        "total_tasks": total_tasks,
        "progress": 0.0 if total_tasks == 0 else completed / total_tasks,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (out_dir / "progress_status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")


def print_snapshot(run_rows: list[dict[str, Any]], completed: int, total: int, preview_rows: int) -> None:
    summary_rows = summarize_rows(run_rows)
    log(f"[SNAPSHOT] completed={completed}/{total} ({(completed / total * 100.0) if total > 0 else 0.0:.1f}%)")
    for row in summary_rows[:preview_rows]:
        log(
            "  "
            f"f={int(row['factory_count'])}, {row['instance']}, runs={int(row['runs_done'])}, "
            f"best={float(row['best']):.3f}, mav={float(row['mav']):.3f}, tav={float(row['tav_s']):.2f}s"
        )


def main() -> None:
    global VERBOSE
    parser = argparse.ArgumentParser(description="Paper-style benchmark runner for LA01-LA20")
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data")
    parser.add_argument("--manifest", type=Path, default=PROJECT_ROOT / "reports" / "benchmark_manifest_la20.csv")
    parser.add_argument("--instances", type=str, nargs="+", default=[])
    parser.add_argument("--factory-counts", type=int, nargs="+", default=[2, 3, 4])
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--seed-base", type=int, default=42)
    parser.add_argument("--pop-size", type=int, default=40)
    parser.add_argument("--pc", type=float, default=0.8)
    parser.add_argument("--pm", type=float, default=0.2)
    parser.add_argument("--max-iter", type=int, default=4000)
    parser.add_argument("--tabu-limit-max", type=int, default=4000)
    parser.add_argument("--tabu-every", type=int, default=1)
    parser.add_argument("--tabu-top-k", type=int, default=-1, help="-1 means whole population")
    parser.add_argument("--use-lb-stop", action="store_true")
    parser.add_argument("--heartbeat-every", type=int, default=20, help="print snapshot every N finished tasks")
    parser.add_argument("--preview-rows", type=int, default=6, help="rows to preview in each snapshot")
    parser.add_argument("--resume", action="store_true", help="resume from existing run csv")
    parser.add_argument("--out-dir", type=Path, default=PROJECT_ROOT / "reports" / "paper_la20_benchmark")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    VERBOSE = not args.quiet

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_rows = load_manifest(args.manifest)
    manifest_map = {row["instance"]: row for row in manifest_rows}
    instances = [x.lower() for x in args.instances] if args.instances else sorted(manifest_map.keys())
    instances = [x for x in instances if x in manifest_map]
    if not instances:
        raise ValueError("No valid instances found. Check --instances or manifest file.")

    runs_path = out_dir / "paper_benchmark_runs.csv"
    if not args.resume and runs_path.exists():
        runs_path.unlink()
    run_rows = read_runs_csv(runs_path) if args.resume else []
    existing_keys: set[tuple[int, str, int]] = set(
        (int(x["factory_count"]), str(x["instance"]), int(x["run_idx"])) for x in run_rows
    )

    config = RunConfig(
        pop_size=args.pop_size,
        pc=args.pc,
        pm=args.pm,
        max_iter=args.max_iter,
        tabu_limit_max=args.tabu_limit_max,
        tabu_every=args.tabu_every,
        tabu_top_k=(None if args.tabu_top_k <= 0 else args.tabu_top_k),
    )
    total_tasks = len(args.factory_counts) * len(instances) * args.runs
    completed = len(run_rows)
    tail: deque[dict[str, Any]] = deque(maxlen=50)
    for row in run_rows[-50:]:
        tail.append(row)

    log(
        "[START] "
        f"instances={len(instances)}, factories={args.factory_counts}, runs={args.runs}, "
        f"total_tasks={total_tasks}, resume={args.resume}, already_done={completed}"
    )

    for factory_count in args.factory_counts:
        for instance in instances:
            meta = manifest_map[instance]
            data_file = args.data_dir / f"{instance}.txt"
            if not data_file.exists():
                log(f"[WARN] skip missing file: {data_file}")
                continue

            for run_idx in range(1, args.runs + 1):
                key = (factory_count, instance, run_idx)
                if key in existing_keys:
                    continue

                seed_value = args.seed_base + (run_idx - 1)
                target_lb = float(meta["lb"]) if args.use_lb_stop else None
                result = run_single(
                    data_file=data_file,
                    factory_count=factory_count,
                    seed_value=seed_value,
                    config=config,
                    target_lb=target_lb,
                )

                run_row = {
                    "factory_count": factory_count,
                    "instance": instance,
                    "run_idx": run_idx,
                    "seed": seed_value,
                    "best_fitness": float(result["best_fitness"]),
                    "elapsed_s": float(result["elapsed_s"]),
                    "iterations": int(result["iterations"]),
                    "lb": float(meta["lb"]),
                    "ub": float(ub_for_factory(meta, factory_count)),
                    "size": meta["size"],
                }
                append_run_row(runs_path, run_row)
                run_rows.append(run_row)
                tail.append(run_row)
                completed += 1
                progress = (completed / total_tasks * 100.0) if total_tasks > 0 else 0.0
                log(
                    f"[RUN {completed}/{total_tasks} {progress:.1f}%] "
                    f"f={factory_count}, {instance}, run={run_idx}/{args.runs}, "
                    f"seed={seed_value}, best={run_row['best_fitness']:.3f}, "
                    f"iter={run_row['iterations']}, elapsed={run_row['elapsed_s']:.2f}s"
                )

                write_progress_artifacts(run_rows, total_tasks, completed, out_dir, tail)
                if completed == 1 or completed % max(1, args.heartbeat_every) == 0:
                    print_snapshot(run_rows, completed, total_tasks, args.preview_rows)

    summary_rows = summarize_rows(run_rows)
    write_csv(summary_rows, out_dir / "paper_benchmark_summary.csv")
    write_tables(summary_rows, out_dir)
    write_comparison_report(summary_rows, out_dir / "paper_comparison_report.md")
    write_progress_artifacts(run_rows, total_tasks, completed, out_dir, tail)

    log("[DONE] outputs:")
    log(f"  - {runs_path}")
    log(f"  - {out_dir / 'paper_benchmark_summary.csv'}")
    log(f"  - {out_dir / 'table5_la01_la20_reproduced.csv'} / .md")
    log(f"  - {out_dir / 'table6_la01_la20_reproduced.csv'} / .md")
    log(f"  - {out_dir / 'table7_la01_la20_reproduced.csv'} / .md")
    log(f"  - {out_dir / 'paper_comparison_report.md'}")


if __name__ == "__main__":
    main()
