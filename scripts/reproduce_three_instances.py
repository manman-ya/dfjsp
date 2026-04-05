from __future__ import annotations

import argparse
import csv
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
import sys

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dfjsp_ga_ts_py.data import Data
from dfjsp_ga_ts_py.ga import GA
from dfjsp_ga_ts_py.population import get_best, initialize_pop
from dfjsp_ga_ts_py.utils import seed


DEFAULT_LB = {
    "la01": 413,
    "la02": 394,
    "la03": 349,
}


VERBOSE = True


def log(message: str) -> None:
    if VERBOSE:
        print(f"[INFO] {message}", flush=True)


@dataclass
class RunConfig:
    pop_size: int
    pc: float
    pm: float
    max_iter: int
    tabu_limit_max: int
    tabu_top_k: int | None


def run_single(
    data_file: Path,
    factory_count: int,
    seed_value: int,
    config: RunConfig,
    target_lb: int | None = None,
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
        history = [float(max(global_best.fitness_arr))]

        start = time.time()
        completed_iter = 0
        for gen in range(1, config.max_iter + 1):
            next_pop = GA.cross_pop(pop, data)
            GA.mutate_pop(next_pop, data)
            GA.tabu_search_pop(pop, data, max_individuals=config.tabu_top_k)
            GA.update_pop(pop, next_pop)

            new_best = pop[0].clone()
            if max(new_best.fitness_arr) < max(global_best.fitness_arr):
                global_best = new_best

            current_best = float(max(global_best.fitness_arr))
            history.append(current_best)
            completed_iter = gen

            if target_lb is not None and current_best <= float(target_lb):
                break
        elapsed = time.time() - start
    finally:
        GA.CROSS_PROBABLY = old_cross
        GA.MUTATE_PROBABLY = old_mutate
        GA.TABU_LIMIT_MAX = old_tabu_limit

    return {
        "best_fitness": float(max(global_best.fitness_arr)),
        "history": history,
        "elapsed_s": elapsed,
        "iterations": completed_iter,
        "factory_arr": global_best.factory_arr,
        "job_arr": global_best.job_arr,
        "machine_index_arr": global_best.machine_index_arr,
    }


def pad_histories(histories: list[list[float]]) -> np.ndarray:
    max_len = max(len(h) for h in histories)
    padded = np.zeros((len(histories), max_len), dtype=float)
    for i, history in enumerate(histories):
        padded[i, : len(history)] = history
        if len(history) < max_len:
            padded[i, len(history) :] = history[-1]
    return padded


def plot_convergence(instance: str, histories: list[list[float]], out_path: Path) -> None:
    padded = pad_histories(histories)
    x = np.arange(padded.shape[1])
    mean_curve = padded.mean(axis=0)
    best_idx = int(np.argmin(padded[:, -1]))

    plt.figure(figsize=(10, 5))
    for row in padded:
        plt.plot(x, row, color="#b0b0b0", linewidth=0.8, alpha=0.5)
    plt.plot(x, mean_curve, color="#d62728", linewidth=2.0, label="mean of 10 runs")
    plt.plot(x, padded[best_idx], color="#1f77b4", linewidth=2.0, label="best run")
    plt.xlabel("Iteration")
    plt.ylabel("Best Fitness (Makespan)")
    plt.title(f"Convergence Curve - {instance}")
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=160)
    plt.close()


def plot_boxplot(instance: str, values: list[float], out_path: Path) -> None:
    plt.figure(figsize=(6, 5))
    plt.boxplot(values, labels=[instance], patch_artist=True, boxprops={"facecolor": "#8ecae6"})
    plt.ylabel("Best Fitness (Makespan)")
    plt.title(f"Boxplot of Best Fitness over 10 Runs - {instance}")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path, dpi=160)
    plt.close()


def evaluate_parameter_trend(
    instances: list[str],
    data_dir: Path,
    factory_count: int,
    trend_runs: int,
    seed_base: int,
    base_config: RunConfig,
    use_lb_stop: bool,
) -> list[dict[str, Any]]:
    levels = {
        "PS": [10, 20, 30, 40],
        "Pc": [0.6, 0.7, 0.8, 0.9],
        "Pm": [0.05, 0.1, 0.2, 0.3],
        "maxIter": [1000, 2000, 3000, 4000],
    }

    rows: list[dict[str, Any]] = []
    for parameter, values in levels.items():
        log(f"Parameter trend: {parameter} levels={values}")
        for level in values:
            log(f"  Running trend level: {parameter}={level}")
            trial_scores: list[float] = []
            for instance in instances:
                data_file = data_dir / f"{instance}.txt"
                for run_idx in range(trend_runs):
                    seed_value = seed_base + run_idx
                    cfg = RunConfig(
                        pop_size=base_config.pop_size,
                        pc=base_config.pc,
                        pm=base_config.pm,
                        max_iter=base_config.max_iter,
                        tabu_limit_max=base_config.tabu_limit_max,
                        tabu_top_k=base_config.tabu_top_k,
                    )
                    if parameter == "PS":
                        cfg.pop_size = int(level)
                        if cfg.tabu_top_k is not None:
                            cfg.tabu_top_k = min(cfg.tabu_top_k, cfg.pop_size)
                    elif parameter == "Pc":
                        cfg.pc = float(level)
                    elif parameter == "Pm":
                        cfg.pm = float(level)
                    elif parameter == "maxIter":
                        cfg.max_iter = int(level)
                        cfg.tabu_limit_max = int(level)

                    target_lb = DEFAULT_LB.get(instance) if use_lb_stop else None
                    result = run_single(
                        data_file=data_file,
                        factory_count=factory_count,
                        seed_value=seed_value,
                        config=cfg,
                        target_lb=target_lb,
                    )
                    trial_scores.append(float(result["best_fitness"]))
            log(
                f"  Done trend level: {parameter}={level}, "
                f"avg={float(np.mean(trial_scores)):.3f}, "
                f"min={float(np.min(trial_scores)):.3f}, "
                f"max={float(np.max(trial_scores)):.3f}"
            )

            rows.append(
                {
                    "parameter": parameter,
                    "level": float(level),
                    "avg_best_fitness": float(np.mean(trial_scores)),
                    "min_best_fitness": float(np.min(trial_scores)),
                    "max_best_fitness": float(np.max(trial_scores)),
                    "num_trials": len(trial_scores),
                }
            )
    return rows


def plot_parameter_trend(rows: list[dict[str, Any]], out_path: Path) -> None:
    grouped: dict[str, list[tuple[float, float]]] = {"PS": [], "Pc": [], "Pm": [], "maxIter": []}
    for row in rows:
        grouped[row["parameter"]].append((float(row["level"]), float(row["avg_best_fitness"])))
    for key in grouped:
        grouped[key].sort(key=lambda x: x[0])

    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    axes = axes.flatten()
    colors = {"PS": "#1f77b4", "Pc": "#ff7f0e", "Pm": "#2ca02c", "maxIter": "#d62728"}
    titles = {"PS": "PS Trend", "Pc": "Pc Trend", "Pm": "Pm Trend", "maxIter": "maxIter Trend"}

    for ax, parameter in zip(axes, ["PS", "Pc", "Pm", "maxIter"]):
        xs = [x for x, _ in grouped[parameter]]
        ys = [y for _, y in grouped[parameter]]
        ax.plot(xs, ys, marker="o", color=colors[parameter], linewidth=2)
        ax.set_title(titles[parameter])
        ax.set_xlabel(parameter)
        ax.set_ylabel("Average Best Fitness")
        ax.grid(alpha=0.3)

    fig.suptitle("Parameter Trend (3 Instances Average)", fontsize=14)
    fig.tight_layout(rect=[0, 0.02, 1, 0.97])
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def write_csv(rows: list[dict[str, Any]], out_path: Path) -> None:
    if not rows:
        return
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    global VERBOSE
    parser = argparse.ArgumentParser(description="3-instance DFJSP paper-style reproduction and plotting")
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data")
    parser.add_argument("--instances", type=str, nargs="+", default=["la01", "la02", "la03"])
    parser.add_argument("--factory-count", type=int, default=2)
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--seed-base", type=int, default=42)
    parser.add_argument("--pop-size", type=int, default=40)
    parser.add_argument("--pc", type=float, default=0.8)
    parser.add_argument("--pm", type=float, default=0.2)
    parser.add_argument("--max-iter", type=int, default=4000)
    parser.add_argument("--tabu-limit-max", type=int, default=4000)
    parser.add_argument("--tabu-top-k", type=int, default=-1, help="-1 means whole population")
    parser.add_argument("--use-lb-stop", action="store_true", help="stop early when known LB is reached")
    parser.add_argument("--skip-trend", action="store_true")
    parser.add_argument("--trend-runs", type=int, default=1, help="independent runs per level in trend analysis")
    parser.add_argument("--out-dir", type=Path, default=PROJECT_ROOT / "reports" / "three_instance_reproduction")
    parser.add_argument("--quiet", action="store_true", help="disable progress logs")
    args = parser.parse_args()
    VERBOSE = not args.quiet

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    config = RunConfig(
        pop_size=args.pop_size,
        pc=args.pc,
        pm=args.pm,
        max_iter=args.max_iter,
        tabu_limit_max=args.tabu_limit_max,
        tabu_top_k=(None if args.tabu_top_k <= 0 else args.tabu_top_k),
    )
    log(
        "Start reproduction: "
        f"instances={args.instances}, runs={args.runs}, seed_base={args.seed_base}, "
        f"factory_count={args.factory_count}, pop_size={args.pop_size}, "
        f"pc={args.pc}, pm={args.pm}, max_iter={args.max_iter}, "
        f"tabu_limit_max={args.tabu_limit_max}, use_lb_stop={args.use_lb_stop}"
    )

    run_rows: list[dict[str, Any]] = []
    history_map: dict[str, list[list[float]]] = {instance: [] for instance in args.instances}
    best_map: dict[str, list[float]] = {instance: [] for instance in args.instances}

    for instance in args.instances:
        log(f"Instance start: {instance}")
        data_file = args.data_dir / f"{instance}.txt"
        for run_idx in range(args.runs):
            seed_value = args.seed_base + run_idx
            log(f"  Run {run_idx + 1}/{args.runs} start (seed={seed_value})")
            target_lb = DEFAULT_LB.get(instance) if args.use_lb_stop else None
            result = run_single(
                data_file=data_file,
                factory_count=args.factory_count,
                seed_value=seed_value,
                config=config,
                target_lb=target_lb,
            )
            best_fitness = float(result["best_fitness"])
            log(
                f"  Run {run_idx + 1}/{args.runs} done: "
                f"best={best_fitness:.3f}, iterations={int(result['iterations'])}, "
                f"elapsed={float(result['elapsed_s']):.2f}s"
            )
            run_rows.append(
                {
                    "instance": instance,
                    "run_idx": run_idx + 1,
                    "seed": seed_value,
                    "best_fitness": best_fitness,
                    "elapsed_s": float(result["elapsed_s"]),
                    "iterations": int(result["iterations"]),
                }
            )
            history_map[instance].append([float(v) for v in result["history"]])
            best_map[instance].append(best_fitness)
        log(
            f"Instance done: {instance}, "
            f"best_of_10={float(np.min(best_map[instance])):.3f}, "
            f"mean_of_10={float(np.mean(best_map[instance])):.3f}"
        )

    write_csv(run_rows, out_dir / "run_results.csv")
    log(f"Wrote: {out_dir / 'run_results.csv'}")
    with (out_dir / "histories.json").open("w", encoding="utf-8") as f:
        json.dump(history_map, f, ensure_ascii=False, indent=2)
    log(f"Wrote: {out_dir / 'histories.json'}")

    for instance in args.instances:
        log(f"Plotting convergence: {instance}")
        plot_convergence(instance, history_map[instance], out_dir / f"convergence_{instance}.png")
        log(f"Plotting boxplot: {instance}")
        plot_boxplot(instance, best_map[instance], out_dir / f"boxplot_best_{instance}.png")

    combined_rows = []
    for instance in args.instances:
        combined_rows.append(
            {
                "instance": instance,
                "best_of_10": float(np.min(best_map[instance])),
                "mean_of_10": float(np.mean(best_map[instance])),
                "std_of_10": float(np.std(best_map[instance])),
            }
        )
    write_csv(combined_rows, out_dir / "best_fitness_summary.csv")
    log(f"Wrote: {out_dir / 'best_fitness_summary.csv'}")

    if not args.skip_trend:
        log("Start parameter trend evaluation")
        trend_rows = evaluate_parameter_trend(
            instances=args.instances,
            data_dir=args.data_dir,
            factory_count=args.factory_count,
            trend_runs=args.trend_runs,
            seed_base=args.seed_base,
            base_config=config,
            use_lb_stop=args.use_lb_stop,
        )
        write_csv(trend_rows, out_dir / "parameter_trend.csv")
        plot_parameter_trend(trend_rows, out_dir / "parameter_trend.png")
        log(f"Wrote: {out_dir / 'parameter_trend.csv'}")
        log(f"Wrote: {out_dir / 'parameter_trend.png'}")
    else:
        log("Skip parameter trend evaluation by --skip-trend")

    log("All done.")


if __name__ == "__main__":
    main()
