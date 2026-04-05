from __future__ import annotations

from typing import Any

from .calculation import estimate, get_accumlated_fitness, estimate_change_machine
from .chrom import Chrom
from .fsg import FSG
from .models import Operation, Tabu
from .tabu_search import Move, TabuSearch
from .utils import RNG, copy_2d_arr, exchange, move as utils_move, move_machine as utils_move_machine


class GA:
    initial_tabu_len = 10
    bound = 6
    TABU_LIMIT_MAX = 3000
    CROSS_PROBABLY = 0.9
    MUTATE_PROBABLY = 0.1

    @staticmethod
    def _tabu_trace(enabled: bool, message: str) -> None:
        if enabled:
            print(message, flush=True)

    @staticmethod
    def _progress_bar(current: int, total: int, width: int = 16) -> str:
        if total <= 0:
            return "." * width
        ratio = current / total
        if ratio < 0:
            ratio = 0
        if ratio > 1:
            ratio = 1
        filled = int(round(ratio * width))
        return "#" * filled + "." * (width - filled)

    @staticmethod
    def _fmt_operation(op) -> str:
        if op is None:
            return "None"
        return f"J{op.job}-O{op.operation_num}"

    @staticmethod
    def _fmt_move(move_type, move) -> str:
        if move is None:
            return "None"
        return f"{move_type.name}({GA._fmt_operation(move[0])} -> {GA._fmt_operation(move[1])})"

    @staticmethod
    def _fail_chain(context: str, message: str) -> None:
        text = f"[CHAIN-CHECK] {context} :: {message}"
        print(text, flush=True)
        raise RuntimeError(text)

    @staticmethod
    def assert_machine_chain_integrity(
        operation_arr: list[list[Operation]],
        data: Any,
        context: str,
        active_jobs: set[int] | None = None,
    ) -> None:
        machine_to_operations: list[list[Operation]] = [[] for _ in range(data.machine_count)]

        if active_jobs is None:
            jobs_to_check = range(data.job_count)
        else:
            jobs_to_check = sorted(active_jobs)

        for job in jobs_to_check:
            for operation_num in range(data.operation_count[job]):
                operation = operation_arr[job][operation_num]
                if operation.mp is operation or operation.ms is operation:
                    GA._fail_chain(context, f"self-loop detected at {GA._fmt_operation(operation)}")

                if operation.machine_index < 0 or operation.machine_index >= len(data.process_machine[job][operation_num]):
                    GA._fail_chain(
                        context,
                        f"invalid machine_index at {GA._fmt_operation(operation)}: {operation.machine_index}",
                    )

                machine = data.process_machine[job][operation_num][operation.machine_index]
                if machine < 0 or machine >= data.machine_count:
                    GA._fail_chain(
                        context,
                        f"invalid machine id at {GA._fmt_operation(operation)}: {machine}",
                    )
                machine_to_operations[machine].append(operation)

        for machine, operations in enumerate(machine_to_operations):
            if not operations:
                continue

            starts = [op for op in operations if op.mp is None]
            if len(starts) != 1:
                GA._fail_chain(
                    context,
                    f"machine {machine} start-node count invalid: {len(starts)}",
                )

            visited: set[Operation] = set()
            cur = starts[0]
            steps = 0
            while cur is not None:
                if cur in visited:
                    GA._fail_chain(
                        context,
                        f"cycle detected while traversing machine {machine} at {GA._fmt_operation(cur)}",
                    )
                visited.add(cur)

                cur_machine = data.process_machine[cur.job][cur.operation_num][cur.machine_index]
                if cur_machine != machine:
                    GA._fail_chain(
                        context,
                        f"machine mismatch in chain at {GA._fmt_operation(cur)}: "
                        f"expected={machine}, actual={cur_machine}",
                    )

                if cur.ms is not None and cur.ms.mp is not cur:
                    GA._fail_chain(
                        context,
                        f"broken forward-link at {GA._fmt_operation(cur)}",
                    )
                if cur.mp is not None and cur.mp.ms is not cur:
                    GA._fail_chain(
                        context,
                        f"broken backward-link at {GA._fmt_operation(cur)}",
                    )

                cur = cur.ms
                steps += 1
                if steps > len(operations) + 1:
                    GA._fail_chain(
                        context,
                        f"abnormal traversal length on machine {machine}",
                    )

            if len(visited) != len(operations):
                GA._fail_chain(
                    context,
                    f"machine {machine} disconnected chain: visited={len(visited)}, total={len(operations)}",
                )

            ordered = sorted(operations, key=lambda op: op.machine_location)
            for idx, op in enumerate(ordered):
                if op.machine_location != idx:
                    GA._fail_chain(
                        context,
                        f"machine_location gap on machine {machine} at {GA._fmt_operation(op)}: "
                        f"location={op.machine_location}, expected={idx}",
                    )

                expected_prev = ordered[idx - 1] if idx > 0 else None
                expected_next = ordered[idx + 1] if idx < len(ordered) - 1 else None
                if op.mp is not expected_prev or op.ms is not expected_next:
                    GA._fail_chain(
                        context,
                        f"order-pointer mismatch on machine {machine} at {GA._fmt_operation(op)}",
                    )

    @staticmethod
    def cross_pop(pop: list[FSG], data: Any) -> list[FSG]:
        next_pop: list[FSG] = [None for _ in range(len(pop))]  # type: ignore[list-item]
        accumlate_fitness = get_accumlated_fitness(pop)
        for i in range(len(next_pop)):
            parents = GA.roulette_two(pop, accumlate_fitness)
            if GA.is_crossed():
                next_pop[i] = GA.cross(parents[0], parents[1], data)
            else:
                next_pop[i] = parents[0].clone()
        return next_pop

    @staticmethod
    def roulette_two(pop: list[FSG], accumlate_fitness: list[float]) -> list[FSG]:
        if len(pop) < 2:
            raise ValueError("roulette_two requires population size >= 2")
        result = [None, None]  # type: ignore[list-item]
        choose_pop = RNG.random()
        for i, threshold in enumerate(accumlate_fitness):
            if choose_pop < threshold:
                result[0] = pop[i]
                break
        while True:
            choose_pop = RNG.random()
            for i, threshold in enumerate(accumlate_fitness):
                if choose_pop < threshold:
                    result[1] = pop[i]
                    break
            if result[1] is not result[0]:
                break
        return result  # type: ignore[return-value]

    @staticmethod
    def is_crossed() -> bool:
        return RNG.random() < GA.CROSS_PROBABLY

    @staticmethod
    def critical_factory_index(fsg: FSG) -> int:
        if not fsg.fitness_arr:
            return 0
        critical = 0
        best = fsg.fitness_arr[0]
        for i, value in enumerate(fsg.fitness_arr[1:], 1):
            if value > best:
                best = value
                critical = i
        return critical

    @staticmethod
    def _choose_critical_segment(
        num: int,
        validator,
        max_try: int = 80,
    ) -> list[int]:
        if num <= 1:
            return [0, 0]
        for _ in range(max_try):
            point = GA.choose_two_point(num)
            if validator(point[0], point[1]):
                return point
        return GA.choose_two_point(num)

    @staticmethod
    def cross(father: FSG, mother: FSG, data: Any) -> FSG:
        father_critical = GA.critical_factory_index(father)
        mother_critical = GA.critical_factory_index(mother)
        choose = RNG.randrange(3)
        if choose == 0:
            return GA.cross_factory(father, mother, father_critical, mother_critical)
        if choose == 1:
            return GA.cross_job(father, mother, data, father_critical, mother_critical)
        return GA.cross_machine(father, mother, father_critical, mother_critical)

    @staticmethod
    def cross_factory(father: FSG, mother: FSG, father_critical: int, mother_critical: int) -> FSG:
        offspring = father.clone()
        offspring_factory = offspring.factory_arr
        mother_factory = mother.factory_arr
        def contains_critical(start: int, end: int) -> bool:
            for i in range(start, end + 1):
                if father.factory_arr[i] == father_critical or mother.factory_arr[i] == mother_critical:
                    return True
            return False

        cross_point = GA._choose_critical_segment(len(offspring_factory), contains_critical)
        for i in range(cross_point[0], cross_point[1] + 1):
            offspring_factory[i] = mother_factory[i]
        return offspring

    @staticmethod
    def cross_job(father: FSG, mother: FSG, data: Any, father_critical: int, mother_critical: int) -> FSG:
        offspring = father.clone()
        off_job_arr = offspring.job_arr

        critical_jobs = set()
        for job in range(data.job_count):
            if father.factory_arr[job] == father_critical or mother.factory_arr[job] == mother_critical:
                critical_jobs.add(job)
        if not critical_jobs:
            return offspring

        job_set_1: set[int] = set()
        job_set_2: set[int] = set()
        for job in sorted(critical_jobs):
            if RNG.randrange(2) == 0:
                job_set_1.add(job)
            else:
                job_set_2.add(job)
        if not job_set_1:
            chosen = RNG.choice(tuple(critical_jobs))
            job_set_1.add(chosen)
            job_set_2.discard(chosen)
        if not job_set_2:
            remainder = [job for job in critical_jobs if job not in job_set_1]
            if remainder:
                chosen = RNG.choice(remainder)
                job_set_2.add(chosen)
                job_set_1.discard(chosen)

        remain_mother_stack = [job for job in mother.job_arr if job in job_set_2]
        stack_index = 0
        for i, job in enumerate(off_job_arr):
            if job in job_set_2 and stack_index < len(remain_mother_stack):
                off_job_arr[i] = remain_mother_stack[stack_index]
                stack_index += 1
        return offspring

    @staticmethod
    def cross_machine(father: FSG, mother: FSG, father_critical: int, mother_critical: int) -> FSG:
        offspring = father.clone()
        off_machine_index_arr = offspring.machine_index_arr
        mother_machine_index_arr = mother.machine_index_arr
        def contains_critical_job(start: int, end: int) -> bool:
            for job in range(start, end + 1):
                if father.factory_arr[job] == father_critical or mother.factory_arr[job] == mother_critical:
                    return True
            return False

        cross_point = GA._choose_critical_segment(len(off_machine_index_arr), contains_critical_job)
        for i in range(cross_point[0], cross_point[1] + 1):
            if len(off_machine_index_arr[i]) >= 0:
                off_machine_index_arr[i][:] = mother_machine_index_arr[i][:]
        return offspring

    @staticmethod
    def assign_job_two_group(total_job: int) -> list[list[int]]:
        result = [[], []]
        for i in range(total_job):
            p = RNG.randrange(2)
            result[p].append(i)
        return result

    @staticmethod
    def choose_two_point(num: int) -> list[int]:
        if num <= 1:
            return [0, 0]
        a = RNG.randrange(num)
        b = RNG.randrange(num)
        while b == a:
            b = RNG.randrange(num)
        if a > b:
            a, b = b, a
        return [a, b]

    @staticmethod
    def mutate_pop(pop: list[FSG], data: Any) -> None:
        for fsg in pop:
            if GA.is_mutated():
                GA.mutate(fsg, data)

    @staticmethod
    def is_mutated() -> bool:
        return RNG.random() < GA.MUTATE_PROBABLY

    @staticmethod
    def mutate(fsg: FSG, data: Any) -> None:
        critical_factory = GA.critical_factory_index(fsg)
        choose = RNG.randrange(3)
        if choose == 0:
            GA.mutate_factory(fsg, data, critical_factory)
        elif choose == 1:
            GA.mutate_job(fsg, data, critical_factory)
        else:
            GA.mutate_machine(fsg, data, critical_factory)

    @staticmethod
    def mutate_factory(fsg: FSG, data: Any, critical_factory: int) -> None:
        if data.factory_count <= 1:
            return
        factory_arr = fsg.factory_arr
        critical_jobs = [job for job, factory in enumerate(factory_arr) if factory == critical_factory]
        if critical_jobs:
            choose_job = critical_jobs[RNG.randrange(len(critical_jobs))]
        else:
            choose_job = RNG.randrange(len(factory_arr))
        initial_factory = factory_arr[choose_job]
        new_factory = initial_factory
        while new_factory == initial_factory:
            new_factory = RNG.randrange(data.factory_count)
        factory_arr[choose_job] = new_factory

    @staticmethod
    def mutate_job(fsg: FSG, data: Any, critical_factory: int) -> None:
        job_arr = fsg.job_arr
        jobs = [job for job, factory in enumerate(fsg.factory_arr) if factory == critical_factory]
        if len(jobs) < 2:
            return
        choosed_two_job = GA.choose_two_job(jobs)
        GA.change_job_order(job_arr, choosed_two_job)

    @staticmethod
    def mutate_machine(fsg: FSG, data: Any, critical_factory: int) -> None:
        machine_index_arr = fsg.machine_index_arr
        critical_jobs = [job for job, factory in enumerate(fsg.factory_arr) if factory == critical_factory]
        for job in critical_jobs:
            if not machine_index_arr[job]:
                continue
            op = RNG.randrange(len(machine_index_arr[job]))
            if len(data.process_machine[job][op]) != 1:
                new_index = RNG.randrange(len(data.process_machine[job][op]))
                while new_index == machine_index_arr[job][op]:
                    new_index = RNG.randrange(len(data.process_machine[job][op]))
                machine_index_arr[job][op] = new_index

    @staticmethod
    def job_to_factory(fsg: FSG, data: Any) -> list[list[int]]:
        job_to_factory_list = [[] for _ in range(data.factory_count)]
        for i, factory_num in enumerate(fsg.factory_arr):
            job_to_factory_list[factory_num].append(i)
        return job_to_factory_list

    @staticmethod
    def job_big2_factory(job_to_factory_list: list[list[int]]) -> list[int]:
        return [i for i, jobs in enumerate(job_to_factory_list) if len(jobs) >= 2]

    @staticmethod
    def choose_two_job(jobs: list[int]) -> list[int]:
        if len(jobs) < 2:
            raise ValueError("job count must be >= 2")
        a = RNG.randrange(len(jobs))
        b = RNG.randrange(len(jobs))
        while b == a:
            b = RNG.randrange(len(jobs))
        return [jobs[a], jobs[b]]

    @staticmethod
    def change_job_order(job_arr: list[int], choosed_job: list[int]) -> None:
        list_0 = [i for i, job in enumerate(job_arr) if job == choosed_job[0]]
        list_1 = [i for i, job in enumerate(job_arr) if job == choosed_job[1]]
        code = [list_0[RNG.randrange(len(list_0))], list_1[RNG.randrange(len(list_1))]]
        exchange(job_arr, code[0], code[1])

    @staticmethod
    def tabu_search_pop(
        pop: list[FSG],
        data: Any,
        max_individuals: int | None = None,
        trace_tabu: bool = False,
        trace_tabu_every: int = 1,
        trace_tabu_brief: bool = False,
        trace_tabu_brief_every: int = 50,
        generation: int | None = None,
        assert_chains: bool = False,
    ) -> None:
        if max_individuals is None:
            selected_pop = pop
        else:
            if max_individuals <= 0:
                return
            selected_pop = pop[: min(max_individuals, len(pop))]

        for selected_index, fsg in enumerate(selected_pop):
            factory_arr = fsg.factory_arr
            job_arr = fsg.job_arr
            machine_index_arr = fsg.machine_index_arr
            critical_factory = GA.critical_factory_index(fsg)

            job_list_of_factory = [[] for _ in range(data.factory_count)]
            for job in job_arr:
                factory = factory_arr[job]
                job_list_of_factory[factory].append(job)

            critical_code = list(job_list_of_factory[critical_factory])
            cloned_machine_index_arr = copy_2d_arr(machine_index_arr)
            if trace_tabu_brief:
                GA._tabu_trace(
                    True,
                    f"[TABU-BRIEF][gen={generation}][ind={selected_index}][factory={critical_factory}] "
                    f"dispatch: codeLen={len(critical_code)}, uniqueJobs={len(set(critical_code))}",
                )
            critical_chrom = GA.tabu_search_chrom(
                Chrom(critical_code, cloned_machine_index_arr, data),
                data,
                trace_tabu=trace_tabu,
                trace_tabu_every=trace_tabu_every,
                trace_tabu_brief=trace_tabu_brief,
                trace_tabu_brief_every=trace_tabu_brief_every,
                generation=generation,
                selected_index=selected_index,
                factory_index=critical_factory,
                assert_chains=assert_chains,
            )

            new_job_arr = [0 for _ in range(data.total_operation)]
            start = 0
            for factory_idx in range(data.factory_count):
                code = critical_chrom.code if factory_idx == critical_factory else job_list_of_factory[factory_idx]
                for job in code:
                    new_job_arr[start] = job
                    start += 1
            fsg.job_arr = new_job_arr

            new_machine_index_arr = copy_2d_arr(machine_index_arr)
            job_set = set(critical_chrom.code)
            for job in job_set:
                for k in range(data.operation_count[job]):
                    new_machine_index_arr[job][k] = critical_chrom.machine_index_arr[job][k]
            fsg.machine_index_arr = new_machine_index_arr

            new_fitness_arr = fsg.fitness_arr.copy()
            new_fitness_arr[critical_factory] = critical_chrom.fitness
            fsg.fitness_arr = new_fitness_arr

    @staticmethod
    def tabu_search_chrom(
        chrom: Chrom,
        data: Any,
        trace_tabu: bool = False,
        trace_tabu_every: int = 1,
        trace_tabu_brief: bool = False,
        trace_tabu_brief_every: int = 50,
        generation: int | None = None,
        selected_index: int | None = None,
        factory_index: int | None = None,
        assert_chains: bool = False,
    ) -> Chrom:
        history_best = chrom.clone()
        if not chrom.code or len(chrom.code) == data.operation_count[chrom.code[0]]:
            GA._tabu_trace(
                trace_tabu,
                f"[TABU][gen={generation}][ind={selected_index}][factory={factory_index}] "
                f"skip: empty-or-single-job-factory, codeLen={len(chrom.code)}",
            )
            return history_best

        tabu_len = GA.initial_tabu_len + RNG.randrange(GA.bound)
        job_list = list(dict.fromkeys(chrom.code))
        tabu_search = TabuSearch(tabu_len, chrom.operation_arr, job_list, data)
        chrom.fitness = tabu_search.getPathFitness()
        tabu_table: list[Tabu] = []

        small_not_change = 0
        big_change_times = 0
        iteration = 0

        GA._tabu_trace(
            trace_tabu,
            f"[TABU][gen={generation}][ind={selected_index}][factory={factory_index}] "
            f"start: codeLen={len(chrom.code)}, jobCount={len(job_list)}, "
            f"initialPathFitness={chrom.fitness}, tabuLen={tabu_len}, tabuLimit={GA.TABU_LIMIT_MAX}",
        )
        if assert_chains:
            GA.assert_machine_chain_integrity(
                chrom.operation_arr,
                data,
                context=f"gen={generation},ind={selected_index},factory={factory_index},iter=0",
                active_jobs=set(job_list),
            )

        while big_change_times <= GA.TABU_LIMIT_MAX:
            iteration += 1
            applied_move = False
            l_0_tov = tabu_search.getL_0Tov()
            l_u_ton = tabu_search.getL_uTon()

            move_map = tabu_search.feasible_move(data)
            operation_candidates: list[tuple[int, int, Move, list[Operation]]] = []
            current_chosen_index = 0
            rand_chosen_tuple_of_move = None
            rand_chosen_index = RNG.randrange(tabu_search.getMoveSize()) if tabu_search.getMoveSize() != 0 else -1

            for move_type in Move:
                for move in move_map[move_type]:
                    estimate_fitness = estimate(move_type, l_0_tov, l_u_ton, move, data)
                    operation_candidates.append((estimate_fitness, current_chosen_index, move_type, move))
                    if current_chosen_index == rand_chosen_index:
                        rand_chosen_tuple_of_move = (estimate_fitness, current_chosen_index, move_type, move)
                    current_chosen_index += 1

            operation_candidates.sort(key=lambda x: x[0])
            chosen_move = None
            for current_move in operation_candidates:
                if current_move[0] < history_best.fitness or not GA.is_forbid(
                    chrom.operation_arr, current_move[2], current_move[3], tabu_table, data
                ):
                    chosen_move = current_move
                    break

            changed_machine_map = tabu_search.feasible_machine_move(data)
            machine_candidates: list[tuple[int, int, Operation, Operation | None, Operation | None, int]] = []
            for operation, value in changed_machine_map.items():
                machines = value.machines
                locations = value.locations
                for i, machine in enumerate(machines):
                    location = locations[i]
                    if location is None:
                        continue
                    cur = location[0]
                    target_next = location[1].ms
                    visited: set[Operation] = set()
                    while cur is not target_next:
                        if cur is None or cur in visited:
                            break
                        visited.add(cur)
                        u = cur.mp
                        v = cur
                        if operation is u or operation is v:
                            cur = cur.ms
                            continue
                        res = estimate_change_machine(operation, machine, u, v, l_0_tov, l_u_ton, data)
                        machine_candidates.append((res, len(machine_candidates), operation, u, v, machine))
                        cur = cur.ms
                    u = location[1]
                    v = cur
                    if operation is u or operation is v:
                        continue
                    res = estimate_change_machine(operation, machine, u, v, l_0_tov, l_u_ton, data)
                    machine_candidates.append((res, len(machine_candidates), operation, u, v, machine))

            machine_candidates.sort(key=lambda x: x[0])
            chosen_machine_move = None
            for current_machine_move in machine_candidates:
                if current_machine_move[0] < history_best.fitness or not GA.is_forbid_machine(
                    current_machine_move[2], current_machine_move[5], current_machine_move[3], current_machine_move[4],
                    tabu_table, chrom.operation_arr, data
                ):
                    chosen_machine_move = current_machine_move
                    break

            if trace_tabu and iteration % max(1, trace_tabu_every) == 0:
                move_counts = ", ".join(f"{m.name}:{len(move_map[m])}" for m in Move)
                best_operation_candidate = (
                    f"est={operation_candidates[0][0]}, {GA._fmt_move(operation_candidates[0][2], operation_candidates[0][3])}"
                    if operation_candidates else "None"
                )
                best_machine_candidate = (
                    f"est={machine_candidates[0][0]}, op={GA._fmt_operation(machine_candidates[0][2])}, "
                    f"machine={machine_candidates[0][5]}, "
                    f"u={GA._fmt_operation(machine_candidates[0][3])}, v={GA._fmt_operation(machine_candidates[0][4])}"
                    if machine_candidates else "None"
                )
                GA._tabu_trace(
                    True,
                    f"[TABU][gen={generation}][ind={selected_index}][factory={factory_index}][iter={iteration}] "
                    f"path={tabu_search.getPathFitness()}, historyBest={history_best.fitness}, "
                    f"smallNC={small_not_change}, bigNC={big_change_times}, tabuSize={len(tabu_table)}, "
                    f"moveSize={tabu_search.getMoveSize()}, opCandidates={len(operation_candidates)}, "
                    f"machineCandidates={len(machine_candidates)}, moveCounts=({move_counts})",
                )
                GA._tabu_trace(
                    True,
                    f"    bestOpCandidate: {best_operation_candidate}; "
                    f"bestMachineCandidate: {best_machine_candidate}",
                )
            elif trace_tabu_brief and iteration % max(1, trace_tabu_brief_every) == 0:
                progress_bar = GA._progress_bar(big_change_times, GA.TABU_LIMIT_MAX)
                GA._tabu_trace(
                    True,
                    f"[TABU-BRIEF][gen={generation}][ind={selected_index}][factory={factory_index}] "
                    f"iter={iteration}, path={tabu_search.getPathFitness()}, best={history_best.fitness}, "
                    f"stagnation={big_change_times}/{GA.TABU_LIMIT_MAX} [{progress_bar}], "
                    f"moveSize={tabu_search.getMoveSize()}, machineCandidates={len(machine_candidates)}",
                )

            if small_not_change == 200:
                if tabu_search.getMoveSize() + len(machine_candidates) == 0:
                    current_fitness = tabu_search.getPathFitness()
                    if current_fitness < history_best.fitness:
                        chrom.transfer_code(job_list, data)
                        for job in job_list:
                            for i in range(data.operation_count[job]):
                                chrom.machine_index_arr[job][i] = chrom.operation_arr[job][i].machine_index
                        chrom.fitness = current_fitness
                        history_best = chrom.clone()
                    GA._tabu_trace(
                        trace_tabu,
                        f"[TABU][gen={generation}][ind={selected_index}][factory={factory_index}][iter={iteration}] "
                        "stop: no-feasible-move after stagnation",
                    )
                    break

                rand_index = RNG.randrange(tabu_search.getMoveSize() + len(machine_candidates))
                if rand_index >= tabu_search.getMoveSize():
                    chosen_machine_move = machine_candidates[rand_index - tabu_search.getMoveSize()]
                    GA.execute_machine_move(chrom, tabu_table, chosen_machine_move, tabu_search, data)
                    applied_move = True
                    GA._tabu_trace(
                        trace_tabu,
                        f"    apply(random-machine): op={GA._fmt_operation(chosen_machine_move[2])}, "
                        f"machine={chosen_machine_move[5]}, u={GA._fmt_operation(chosen_machine_move[3])}, "
                        f"v={GA._fmt_operation(chosen_machine_move[4])}",
                    )
                else:
                    if rand_chosen_tuple_of_move is not None:
                        chosen_move = rand_chosen_tuple_of_move
                        GA.execute_operation_move(tabu_table, chosen_move, tabu_search, data)
                        applied_move = True
                        GA._tabu_trace(
                            trace_tabu,
                            f"    apply(random-op): {GA._fmt_move(chosen_move[2], chosen_move[3])}",
                        )
                small_not_change = -1
            else:
                if chosen_move is None and chosen_machine_move is not None:
                    GA.execute_machine_move(chrom, tabu_table, chosen_machine_move, tabu_search, data)
                    applied_move = True
                    GA._tabu_trace(
                        trace_tabu,
                        f"    apply(machine): op={GA._fmt_operation(chosen_machine_move[2])}, "
                        f"machine={chosen_machine_move[5]}, u={GA._fmt_operation(chosen_machine_move[3])}, "
                        f"v={GA._fmt_operation(chosen_machine_move[4])}",
                    )
                elif chosen_move is not None and chosen_machine_move is None:
                    GA.execute_operation_move(tabu_table, chosen_move, tabu_search, data)
                    applied_move = True
                    GA._tabu_trace(
                        trace_tabu,
                        f"    apply(op): {GA._fmt_move(chosen_move[2], chosen_move[3])}",
                    )
                elif chosen_move is not None and chosen_machine_move is not None:
                    if chosen_move[0] <= chosen_machine_move[0]:
                        GA.execute_operation_move(tabu_table, chosen_move, tabu_search, data)
                        applied_move = True
                        GA._tabu_trace(
                            trace_tabu,
                            f"    apply(best-op<=machine): {GA._fmt_move(chosen_move[2], chosen_move[3])}",
                        )
                    else:
                        GA.execute_machine_move(chrom, tabu_table, chosen_machine_move, tabu_search, data)
                        applied_move = True
                        GA._tabu_trace(
                            trace_tabu,
                            f"    apply(best-machine<op): op={GA._fmt_operation(chosen_machine_move[2])}, "
                            f"machine={chosen_machine_move[5]}, u={GA._fmt_operation(chosen_machine_move[3])}, "
                            f"v={GA._fmt_operation(chosen_machine_move[4])}",
                        )
                else:
                    if tabu_search.getMoveSize() + len(machine_candidates) == 0:
                        current_fitness = tabu_search.getPathFitness()
                        if current_fitness < history_best.fitness:
                            chrom.transfer_code(job_list, data)
                            for job in job_list:
                                for i in range(data.operation_count[job]):
                                    chrom.machine_index_arr[job][i] = chrom.operation_arr[job][i].machine_index
                            chrom.fitness = current_fitness
                            history_best = chrom.clone()
                        GA._tabu_trace(
                            trace_tabu,
                            f"[TABU][gen={generation}][ind={selected_index}][factory={factory_index}][iter={iteration}] "
                            "stop: no-feasible-move",
                        )
                        break

                    rand_index = RNG.randrange(tabu_search.getMoveSize() + len(machine_candidates))
                    if rand_index >= tabu_search.getMoveSize():
                        chosen_machine_move = machine_candidates[rand_index - tabu_search.getMoveSize()]
                        GA.execute_machine_move(chrom, tabu_table, chosen_machine_move, tabu_search, data)
                        applied_move = True
                        GA._tabu_trace(
                            trace_tabu,
                            f"    apply(fallback-random-machine): op={GA._fmt_operation(chosen_machine_move[2])}, "
                            f"machine={chosen_machine_move[5]}, u={GA._fmt_operation(chosen_machine_move[3])}, "
                            f"v={GA._fmt_operation(chosen_machine_move[4])}",
                        )
                    else:
                        if rand_chosen_tuple_of_move is not None:
                            chosen_move = rand_chosen_tuple_of_move
                            GA.execute_operation_move(tabu_table, chosen_move, tabu_search, data)
                            applied_move = True
                            GA._tabu_trace(
                                trace_tabu,
                                f"    apply(fallback-random-op): {GA._fmt_move(chosen_move[2], chosen_move[3])}",
                            )
                        elif machine_candidates:
                            chosen_machine_move = machine_candidates[RNG.randrange(len(machine_candidates))]
                            GA.execute_machine_move(chrom, tabu_table, chosen_machine_move, tabu_search, data)
                            applied_move = True
                            GA._tabu_trace(
                                trace_tabu,
                                f"    apply(fallback-machine-only): op={GA._fmt_operation(chosen_machine_move[2])}, "
                                f"machine={chosen_machine_move[5]}, u={GA._fmt_operation(chosen_machine_move[3])}, "
                                f"v={GA._fmt_operation(chosen_machine_move[4])}",
                            )
                small_not_change = -1

            if assert_chains and applied_move:
                GA.assert_machine_chain_integrity(
                    chrom.operation_arr,
                    data,
                    context=(
                        f"gen={generation},ind={selected_index},factory={factory_index},"
                        f"iter={iteration}"
                    ),
                    active_jobs=set(job_list),
                )

            tabu_search = TabuSearch(tabu_len, chrom.operation_arr, job_list, data)
            current_fitness = tabu_search.getPathFitness()
            if current_fitness < history_best.fitness:
                chrom.transfer_code(job_list, data)
                for job in job_list:
                    for i in range(data.operation_count[job]):
                        chrom.machine_index_arr[job][i] = chrom.operation_arr[job][i].machine_index
                chrom.fitness = current_fitness
                history_best = chrom.clone()
                big_change_times = 0
                small_not_change = 0
                GA._tabu_trace(
                    trace_tabu,
                    f"    improve: currentPathFitness={current_fitness}, "
                    f"newHistoryBest={history_best.fitness}, resetCounters",
                )
            else:
                big_change_times += 1
                small_not_change += 1
                GA._tabu_trace(
                    trace_tabu,
                    f"    no-improve: currentPathFitness={current_fitness}, "
                    f"historyBest={history_best.fitness}, smallNC={small_not_change}, bigNC={big_change_times}",
                )

            for tabu in list(tabu_table):
                tabu.len -= 1
                if tabu.len == 0:
                    tabu_table.remove(tabu)

        GA._tabu_trace(
            trace_tabu,
            f"[TABU][gen={generation}][ind={selected_index}][factory={factory_index}] "
            f"end: finalHistoryBest={history_best.fitness}, finalCodeLen={len(history_best.code)}",
        )
        if trace_tabu_brief:
            GA._tabu_trace(
                True,
                f"[TABU-BRIEF][gen={generation}][ind={selected_index}][factory={factory_index}] "
                f"done: best={history_best.fitness}, finalCodeLen={len(history_best.code)}",
            )
        return history_best

    @staticmethod
    def update_pop(pop: list[FSG], next_pop: list[FSG]) -> None:
        combined_pop = list(pop) + list(next_pop)
        combined_pop.sort(key=lambda fsg: max(fsg.fitness_arr))
        for i in range(len(pop)):
            pop[i] = combined_pop[i]

    @staticmethod
    def execute_operation_move(tabu_table: list[Tabu], chosen_move, tabu_search: TabuSearch, data: Any) -> None:
        tabu_len = GA.initial_tabu_len + RNG.randrange(GA.bound)
        tabu_table.append(Tabu.create_tabu(chosen_move[2], chosen_move[3], tabu_len + 1, data))
        tabu_search.move(chosen_move[2], chosen_move[3])
        if chosen_move[3][0].job == chosen_move[3][1].job:
            tabu_search.move(chosen_move[2], [chosen_move[3][1], chosen_move[3][0]])

    @staticmethod
    def execute_machine_move(chrom: Chrom, tabu_table: list[Tabu], chosen_machine_move, tabu_search: TabuSearch, data: Any) -> None:
        if chosen_machine_move[2] is chosen_machine_move[3] or chosen_machine_move[2] is chosen_machine_move[4]:
            return
        origin_machine = data.process_machine[chosen_machine_move[2].job][chosen_machine_move[2].operation_num][chosen_machine_move[2].machine_index]
        new_machine = chosen_machine_move[5]
        chrom.operation_count_on_machine[origin_machine] -= 1
        chrom.operation_count_on_machine[new_machine] += 1
        tabu_len = GA.initial_tabu_len + RNG.randrange(GA.bound)
        location = chosen_machine_move[2].machine_location
        tabu_table.append(Tabu(origin_machine, [location], [chosen_machine_move[2]], tabu_len + 1))
        tabu_search.move_machine(chosen_machine_move[2], chosen_machine_move[5], chosen_machine_move[3], chosen_machine_move[4], data)

    @staticmethod
    def is_forbid(operation_arr, move_type, move, tabu_table, data) -> bool:
        from .utils import is_forbid

        return is_forbid(operation_arr, move_type, move, tabu_table, data)

    @staticmethod
    def is_forbid_machine(insert_op, insert_machine, u, v, tabu_table, operation_arr, data) -> bool:
        from .utils import is_forbid_machine

        return is_forbid_machine(insert_op, insert_machine, u, v, tabu_table, operation_arr, data)
