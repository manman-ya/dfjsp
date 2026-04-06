from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean

from .data import Data
from .decode import print_of_single_factory
from .ga import GA
from .population import get_best, initialize_pop
from .utils import seed


def _bar(value: int, total: int, width: int) -> str:
    if total <= 0:
        return "." * width
    filled = int(round(value / total * width))
    if filled < 0:
        filled = 0
    if filled > width:
        filled = width
    return "#" * filled + "." * (width - filled)


def _job_and_operation_load_by_factory(factory_arr: list[int], data: Data) -> tuple[list[int], list[int]]:
    job_load = [0 for _ in range(data.factory_count)]
    operation_load = [0 for _ in range(data.factory_count)]
    for job, factory in enumerate(factory_arr):
        job_load[factory] += 1
        operation_load[factory] += data.operation_count[job]
    return job_load, operation_load


def _job_sequence_by_factory(job_arr: list[int], factory_arr: list[int], factory_count: int) -> list[list[int]]:
    sequence = [[] for _ in range(factory_count)]
    for job in job_arr:
        sequence[factory_arr[job]].append(job)
    return sequence


def _print_data_overview(data: Data, job_sample: int, op_sample: int) -> None:
    print(
        f"dataSummary: jobs={data.job_count}, machines={data.machine_count}, "
        f"factories={data.factory_count}, totalOperations={data.total_operation}"
    )
    print(f"machineIdBaseInFile: {data.machine_id_base_in_file} (normalizedToInternal=0-based)")
    max_jobs = min(job_sample, data.job_count)
    for job in range(max_jobs):
        print(f"  job {job}: opCount={data.operation_count[job]}")
        max_ops = min(op_sample, data.operation_count[job])
        for operation in range(max_ops):
            machines = data.process_machine[job][operation]
            times = data.process_time[job][operation]
            machine_time = ", ".join(f"M{machine}:{time}" for machine, time in zip(machines, times))
            print(f"    op {operation}: {machine_time}")


def _summarize_population(pop, tag: str) -> None:
    values = [max(fsg.fitness_arr) for fsg in pop]
    print(
        f"{tag} populationStats: "
        f"best={min(values):.2f}, avg={mean(values):.2f}, worst={max(values):.2f}"
    )


def _summarize_individual(tag: str, fsg, data: Data, preview: int, width: int) -> None:
    objective = max(fsg.fitness_arr)
    print(f"{tag} bestObjective={objective:.2f}, perFactoryFitness={fsg.fitness_arr}")

    job_load, operation_load = _job_and_operation_load_by_factory(fsg.factory_arr, data)
    print("  factoryLoadByJobs:")
    total_jobs = sum(job_load)
    for factory, count in enumerate(job_load):
        print(f"    F{factory}: {count:>3}  {_bar(count, total_jobs, width)}")

    print("  factoryLoadByOperations:")
    total_operations = sum(operation_load)
    for factory, count in enumerate(operation_load):
        print(f"    F{factory}: {count:>3}  {_bar(count, total_operations, width)}")

    if data.job_count <= 25:
        print(f"  factoryArr: {fsg.factory_arr}")

    seq = _job_sequence_by_factory(fsg.job_arr, fsg.factory_arr, data.factory_count)
    for factory, jobs in enumerate(seq):
        show = jobs[:preview]
        print(f"  F{factory} jobSeqPreview({len(show)}/{len(jobs)}): {show}")


def _resolve_profile_defaults(profile: str, pop_size: int) -> tuple[int, int, int, float, float]:
    if profile == "lite":
        return 3, max(1, pop_size // 4), 120, 0.9, 0.1
    if profile == "full":
        return 1, pop_size, 3000, 0.9, 0.1
    # paper
    return 1, pop_size, 4000, 0.8, 0.2


def _load_lb_map(manifest_path: Path) -> dict[str, float]:
    if not manifest_path.exists():
        return {}
    lb_map: dict[str, float] = {}
    with manifest_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            instance = row.get("instance", "").strip().lower()
            if not instance:
                continue
            try:
                lb_map[instance] = float(row["lb"])
            except (KeyError, TypeError, ValueError):
                continue
    return lb_map


def main() -> None:
    parser = argparse.ArgumentParser(description="DFJSP GA-TS Python reproduction")
    parser.add_argument("--file", type=str, default=str(Path(__file__).resolve().parents[1] / "data" / "la01.txt"))
    parser.add_argument("--factory-count", type=int, default=3)
    parser.add_argument("--pop-size", type=int, default=40)
    parser.add_argument("--termination-times", type=int, default=30)
    parser.add_argument("--max-iter", type=int, default=-1, help="maximum generations for paper profile")
    parser.add_argument("--target-lb", type=float, default=-1, help="target LB for early stop in paper profile")
    parser.add_argument(
        "--lb-manifest",
        type=str,
        default=str(Path(__file__).resolve().parents[1] / "reports" / "benchmark_manifest_la20.csv"),
        help="csv file that contains instance->lb mapping",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--profile", choices=["lite", "full", "paper"], default="lite")
    parser.add_argument("--pc", type=float, default=-1, help="override crossover probability")
    parser.add_argument("--pm", type=float, default=-1, help="override mutation probability")
    parser.add_argument("--tabu-every", type=int, default=-1, help="apply tabu search every N generations")
    parser.add_argument("--tabu-top-k", type=int, default=-1, help="apply tabu search to top-k individuals")
    parser.add_argument("--tabu-limit-max", type=int, default=-1, help="upper bound of tabu inner-loop rounds")
    parser.add_argument("--print-schedule", action="store_true", help="print per-factory schedule details")
    parser.add_argument("--trace", action="store_true", help="print intermediate process details")
    parser.add_argument("--trace-every", type=int, default=1, help="print trace every N generations")
    parser.add_argument("--trace-preview", type=int, default=12, help="preview length for factory sequences")
    parser.add_argument("--trace-bar-width", type=int, default=24, help="width of ascii bars in trace output")
    parser.add_argument("--trace-job-sample", type=int, default=3, help="how many jobs to preview in data overview")
    parser.add_argument("--trace-op-sample", type=int, default=3, help="how many operations per job to preview")
    parser.add_argument("--trace-tabu", action="store_true", help="print detailed tabu-search iterations")
    parser.add_argument("--trace-tabu-every", type=int, default=1, help="print tabu logs every N iterations")
    parser.add_argument(
        "--trace-tabu-brief",
        action="store_true",
        help="print compact tabu-search heartbeat logs",
    )
    parser.add_argument(
        "--trace-tabu-brief-every",
        type=int,
        default=50,
        help="print compact tabu heartbeat every N iterations",
    )
    parser.add_argument(
        "--assert-chains",
        action="store_true",
        help="validate machine-chain integrity after each applied tabu move; stop on error",
    )
    args = parser.parse_args()

    seed(args.seed)
    data = Data(args.file, args.factory_count)

    default_tabu_every, default_tabu_top_k, default_tabu_limit_max, default_pc, default_pm = _resolve_profile_defaults(
        args.profile,
        args.pop_size,
    )

    tabu_every = args.tabu_every if args.tabu_every > 0 else default_tabu_every
    tabu_top_k = args.tabu_top_k if args.tabu_top_k > 0 else default_tabu_top_k
    tabu_limit_max = args.tabu_limit_max if args.tabu_limit_max > 0 else default_tabu_limit_max
    max_iter = args.max_iter if args.max_iter > 0 else (4000 if args.profile == "paper" else -1)
    target_lb = args.target_lb if args.target_lb >= 0 else None
    if args.profile == "paper" and target_lb is None:
        lb_map = _load_lb_map(Path(args.lb_manifest))
        target_lb = lb_map.get(Path(args.file).stem.lower())

    pc = args.pc if args.pc > 0 else default_pc
    pm = args.pm if args.pm > 0 else default_pm
    GA.CROSS_PROBABLY = pc
    GA.MUTATE_PROBABLY = pm
    GA.TABU_LIMIT_MAX = tabu_limit_max

    pop = initialize_pop(args.pop_size, data)
    global_best = get_best(pop).clone()

    print(f"globalBest: {global_best.fitness_arr}")
    print(
        f"profile: {args.profile}, tabuEvery: {tabu_every}, "
        f"tabuTopK: {min(tabu_top_k, len(pop))}, tabuLimitMax: {GA.TABU_LIMIT_MAX}, "
        f"pc: {GA.CROSS_PROBABLY}, pm: {GA.MUTATE_PROBABLY}, "
        f"maxIter: {max_iter if max_iter > 0 else 'N/A'}, targetLB: {target_lb}"
    )
    if args.trace:
        _print_data_overview(data, args.trace_job_sample, args.trace_op_sample)
        _summarize_population(pop, "init")
        _summarize_individual("init", global_best, data, args.trace_preview, args.trace_bar_width)

    best_not_change = 0
    gen = 0
    stop_reason = ""

    while True:
        if args.profile == "paper":
            if target_lb is not None and max(global_best.fitness_arr) <= target_lb:
                stop_reason = f"lb-reached({target_lb})"
                break
            if max_iter > 0 and gen >= max_iter:
                stop_reason = f"max-iter-reached({max_iter})"
                break
        else:
            if best_not_change > args.termination_times:
                stop_reason = f"termination-times-reached({args.termination_times})"
                break

        if args.trace:
            print(f"gen{gen + 1} start")

        next_pop = GA.cross_pop(pop, data)
        if args.trace:
            print("  phase: crossover done")
        GA.mutate_pop(next_pop, data)
        if args.trace:
            print("  phase: mutation done")

        do_tabu = (gen + 1) % tabu_every == 0
        if do_tabu:
            if args.trace:
                print(f"  phase: tabu-search running on topK={min(tabu_top_k, len(pop))} ...")
            GA.tabu_search_pop(
                pop,
                data,
                max_individuals=tabu_top_k,
                trace_tabu=args.trace_tabu,
                trace_tabu_every=max(1, args.trace_tabu_every),
                trace_tabu_brief=(args.trace_tabu_brief or (args.trace and not args.trace_tabu)),
                trace_tabu_brief_every=max(1, args.trace_tabu_brief_every),
                generation=gen + 1,
                assert_chains=args.assert_chains,
            )
            if args.trace:
                print("  phase: tabu-search done")
        else:
            if args.trace:
                print("  phase: tabu-search skipped by schedule")
        GA.update_pop(pop, next_pop)
        if args.trace:
            print("  phase: population update done")

        new_best = pop[0].clone()
        current_best = max(new_best.fitness_arr)
        best_value = max(global_best.fitness_arr)
        if current_best < best_value:
            global_best = new_best
            best_not_change = 0
        else:
            best_not_change += 1
        gen += 1
        print(f"gen{gen}: {max(global_best.fitness_arr)}")
        if args.trace and gen % max(1, args.trace_every) == 0:
            print(f"  stepSummary: crossed=yes, mutated=yes, tabuApplied={do_tabu}")
            _summarize_population(pop, f"gen{gen}")
            _summarize_individual(f"gen{gen}", pop[0], data, args.trace_preview, args.trace_bar_width)

    print(f"stopReason: {stop_reason}, totalGenerations: {gen}")
    print(f"bestFitness: {max(global_best.fitness_arr)}")
    print(f"factoryArr: {global_best.factory_arr}")
    print(f"jobArr: {global_best.job_arr}")
    print(f"machineIndexArr: {global_best.machine_index_arr}")

    if args.print_schedule:
        job_list_of_factory: list[list[int]] = [[] for _ in range(data.factory_count)]
        for job in global_best.job_arr:
            factory = global_best.factory_arr[job]
            job_list_of_factory[factory].append(job)

        for factory, code in enumerate(job_list_of_factory):
            print(f"factory {factory}:")
            print_of_single_factory(code, global_best.machine_index_arr, data)


if __name__ == "__main__":
    main()
