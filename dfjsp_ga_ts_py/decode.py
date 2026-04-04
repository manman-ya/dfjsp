from __future__ import annotations

from typing import Any

from .data import Data
from .utils import RNG


def fitness_of_single_factory(chrom: Any, code: list[int], machine_index: list[list[int]], data: Data) -> float:
    if not code:
        return 0.0

    gantt_graph_sequence = _initialize_list(data.machine_count)
    gantt_graph_time = _initialize_list(data.machine_count)

    job_start_and_end_time = [
        [[0, 0] for _ in range(data.operation_count[i])]
        for i in range(data.job_count)
    ]
    operations = [0 for _ in range(data.job_count)]

    for job in code:
        operation = operations[job]
        operations[job] += 1
        machine = data.process_machine[job][operation][machine_index[job][operation]]
        process_time = data.process_time[job][operation][machine_index[job][operation]]

        sequence = gantt_graph_sequence[machine]
        time = gantt_graph_time[machine]
        gap = _get_time_gap(time)
        start_and_end_time = [0, 0]

        if operation == 0:
            start_and_end_time = _deal_first_operation(gap, process_time, sequence, time, job, operation)
            job_start_and_end_time[job][operation][0] = start_and_end_time[0]
            job_start_and_end_time[job][operation][1] = start_and_end_time[1]
        else:
            last_operation_finish_time = job_start_and_end_time[job][operation - 1][1]
            sequence_size = len(sequence)
            if sequence_size == 0:
                start_and_end_time[0] = last_operation_finish_time
                _change(start_and_end_time, sequence, time, job_start_and_end_time, job, operation, process_time)
                continue
            for j in range(sequence_size):
                if time[j][0] >= last_operation_finish_time:
                    if j == 0:
                        gap[0] = time[0][0] - last_operation_finish_time
                        start_and_end_time = _insert_gap_has_last_oper(
                            last_operation_finish_time, process_time, sequence, time, gap, job, operation
                        )
                    elif time[j - 1][1] <= last_operation_finish_time:
                        for k in range(j):
                            gap[k] = 0
                        gap[j] = time[j][0] - last_operation_finish_time
                        start_and_end_time = _insert_gap_outer(
                            j, last_operation_finish_time, process_time, sequence, time, gap, job, operation
                        )
                    else:
                        for k in range(j):
                            gap[k] = 0
                        start_and_end_time = _insert_gap_inner(
                            process_time, sequence, time, gap, job, operation
                        )
                    job_start_and_end_time[job][operation][0] = start_and_end_time[0]
                    job_start_and_end_time[job][operation][1] = start_and_end_time[1]
                    break
                if j == len(time) - 1:
                    machine_finish_time = time[len(gap) - 1][1]
                    if last_operation_finish_time >= machine_finish_time:
                        start_and_end_time[0] = last_operation_finish_time
                    else:
                        start_and_end_time[0] = machine_finish_time
                    _change(start_and_end_time, sequence, time, job_start_and_end_time, job, operation, process_time)

    chrom.set_gantt_graph_sequence(gantt_graph_sequence)
    chrom.transfer_graph(data)
    return float(_solve_makespan(job_start_and_end_time))


def decode_of_single_factory(code: list[int], data: Data) -> int:
    if not code:
        return -1

    gantt_graph_sequence = _initialize_list(data.machine_count)
    gantt_graph_time = _initialize_list(data.machine_count)
    job_start_and_end_time = [
        [[0, 0] for _ in range(data.operation_count[i])]
        for i in range(data.job_count)
    ]
    operations = [0 for _ in range(data.job_count)]

    for job in code:
        operation = operations[job]
        operations[job] += 1

        makespan = 10**18
        machine_index = -1
        machine_index_list: list[int] = []
        for j, t in enumerate(data.process_time[job][operation]):
            if t < makespan:
                machine_index_list.clear()
                machine_index_list.append(j)
                makespan = t
            elif t == makespan:
                machine_index_list.append(j)
        machine_index = machine_index_list[RNG.randrange(len(machine_index_list))]

        machine = data.process_machine[job][operation][machine_index]
        process_time = data.process_time[job][operation][machine_index]
        sequence = gantt_graph_sequence[machine]
        time = gantt_graph_time[machine]
        gap = _get_time_gap(time)
        start_and_end_time = [0, 0]

        if operation == 0:
            start_and_end_time = _deal_first_operation(gap, process_time, sequence, time, job, operation)
            job_start_and_end_time[job][operation][0] = start_and_end_time[0]
            job_start_and_end_time[job][operation][1] = start_and_end_time[1]
        else:
            last_operation_finish_time = job_start_and_end_time[job][operation - 1][1]
            sequence_size = len(sequence)
            if sequence_size == 0:
                start_and_end_time[0] = last_operation_finish_time
                _change(start_and_end_time, sequence, time, job_start_and_end_time, job, operation, process_time)
                continue
            for j in range(sequence_size):
                if time[j][0] >= last_operation_finish_time:
                    if j == 0:
                        gap[0] = time[0][0] - last_operation_finish_time
                        start_and_end_time = _insert_gap_has_last_oper(
                            last_operation_finish_time, process_time, sequence, time, gap, job, operation
                        )
                    elif time[j - 1][1] <= last_operation_finish_time:
                        for k in range(j):
                            gap[k] = 0
                        gap[j] = time[j][0] - last_operation_finish_time
                        start_and_end_time = _insert_gap_outer(
                            j, last_operation_finish_time, process_time, sequence, time, gap, job, operation
                        )
                    else:
                        for k in range(j):
                            gap[k] = 0
                        start_and_end_time = _insert_gap_inner(
                            process_time, sequence, time, gap, job, operation
                        )
                    job_start_and_end_time[job][operation][0] = start_and_end_time[0]
                    job_start_and_end_time[job][operation][1] = start_and_end_time[1]
                    break
                if j == len(time) - 1:
                    machine_finish_time = time[len(gap) - 1][1]
                    if last_operation_finish_time >= machine_finish_time:
                        start_and_end_time[0] = last_operation_finish_time
                    else:
                        start_and_end_time[0] = machine_finish_time
                    _change(start_and_end_time, sequence, time, job_start_and_end_time, job, operation, process_time)

    return _solve_makespan(job_start_and_end_time)


def print_of_single_factory(code: list[int], machine_index: list[list[int]], data: Data) -> int:
    if not code:
        return -1

    gantt_graph_sequence = _initialize_list(data.machine_count)
    gantt_graph_time = _initialize_list(data.machine_count)
    job_start_and_end_time = [
        [[0, 0] for _ in range(data.operation_count[i])]
        for i in range(data.job_count)
    ]
    operations = [0 for _ in range(data.job_count)]

    for job in code:
        operation = operations[job]
        operations[job] += 1
        machine = data.process_machine[job][operation][machine_index[job][operation]]
        process_time = data.process_time[job][operation][machine_index[job][operation]]

        sequence = gantt_graph_sequence[machine]
        time = gantt_graph_time[machine]
        gap = _get_time_gap(time)
        start_and_end_time = [0, 0]

        if operation == 0:
            start_and_end_time = _deal_first_operation(gap, process_time, sequence, time, job, operation)
            job_start_and_end_time[job][operation][0] = start_and_end_time[0]
            job_start_and_end_time[job][operation][1] = start_and_end_time[1]
        else:
            last_operation_finish_time = job_start_and_end_time[job][operation - 1][1]
            sequence_size = len(sequence)
            if sequence_size == 0:
                start_and_end_time[0] = last_operation_finish_time
                _change(start_and_end_time, sequence, time, job_start_and_end_time, job, operation, process_time)
                continue
            for j in range(sequence_size):
                if time[j][0] >= last_operation_finish_time:
                    if j == 0:
                        gap[0] = time[0][0] - last_operation_finish_time
                        start_and_end_time = _insert_gap_has_last_oper(
                            last_operation_finish_time, process_time, sequence, time, gap, job, operation
                        )
                    elif time[j - 1][1] <= last_operation_finish_time:
                        for k in range(j):
                            gap[k] = 0
                        gap[j] = time[j][0] - last_operation_finish_time
                        start_and_end_time = _insert_gap_outer(
                            j, last_operation_finish_time, process_time, sequence, time, gap, job, operation
                        )
                    else:
                        for k in range(j):
                            gap[k] = 0
                        start_and_end_time = _insert_gap_inner(
                            process_time, sequence, time, gap, job, operation
                        )
                    job_start_and_end_time[job][operation][0] = start_and_end_time[0]
                    job_start_and_end_time[job][operation][1] = start_and_end_time[1]
                    break
                if j == len(time) - 1:
                    machine_finish_time = time[len(gap) - 1][1]
                    if last_operation_finish_time >= machine_finish_time:
                        start_and_end_time[0] = last_operation_finish_time
                    else:
                        start_and_end_time[0] = machine_finish_time
                    _change(start_and_end_time, sequence, time, job_start_and_end_time, job, operation, process_time)

    print(sorted(set(code)))
    for operation_sequence in gantt_graph_sequence:
        print(f"{len(operation_sequence)} ", end="")
        for job, operation in operation_sequence:
            print(str([job + 1, operation + 1]) + " ", end="")
        print()
    print("=======================")

    for operation_times in gantt_graph_time:
        for start_and_end in operation_times:
            print(str(start_and_end) + " ", end="")
        print()
    print("***********************")

    return _solve_makespan(job_start_and_end_time)


def _initialize_list(machine_count: int) -> list[list[list[int]]]:
    return [[] for _ in range(machine_count)]


def _get_time_gap(time: list[list[int]]) -> list[int]:
    gap: list[int] = []
    for i in range(len(time)):
        if i == 0:
            gap_time = time[i][0]
        else:
            gap_time = time[i][0] - time[i - 1][1]
        gap.append(gap_time)
    return gap


def _deal_first_operation(gap: list[int], process_time: int, sequence, time, job: int, operation: int):
    if len(gap) == 0:
        start_and_end_time = [0, process_time]
        sequence.append((job, operation))
        time.append([0, process_time])
    else:
        start_and_end_time = _insert_gap_first(process_time, sequence, time, gap, job, operation)
    return start_and_end_time


def _insert_gap_first(process_time: int, sequence, time, gap: list[int], job: int, operation: int):
    start_time = -1
    end_time = -1
    for j in range(len(gap)):
        if process_time <= gap[j]:
            if j == 0:
                start_time = 0
                end_time = process_time
            else:
                start_time = time[j - 1][1]
                end_time = start_time + process_time
            sequence.insert(j, (job, operation))
            time.insert(j, [start_time, end_time])
            break
        if j == len(gap) - 1:
            start_time = time[len(gap) - 1][1]
            end_time = start_time + process_time
            sequence.append((job, operation))
            time.append([start_time, end_time])
    return [start_time, end_time]


def _change(start_and_end_time, sequence, time, job_start_and_end_time, job: int, operation: int, process_time: int):
    start_and_end_time[1] = start_and_end_time[0] + process_time
    sequence.append((job, operation))
    time.append([start_and_end_time[0], start_and_end_time[1]])
    job_start_and_end_time[job][operation][0] = start_and_end_time[0]
    job_start_and_end_time[job][operation][1] = start_and_end_time[1]


def _insert_gap_has_last_oper(last_operation_finish_time: int, process_time: int, sequence, time, gap: list[int], job: int, operation: int):
    start_time = -1
    end_time = -1
    for j in range(len(gap)):
        if process_time <= gap[j]:
            if j == 0:
                start_time = last_operation_finish_time
                end_time = start_time + process_time
            else:
                start_time = time[j - 1][1]
                end_time = start_time + process_time
            sequence.insert(j, (job, operation))
            time.insert(j, [start_time, end_time])
            break
        if j == len(gap) - 1:
            start_time = time[len(gap) - 1][1]
            end_time = start_time + process_time
            sequence.append((job, operation))
            time.append([start_time, end_time])
    return [start_time, end_time]


def _insert_gap_outer(target: int, last_operation_finish_time: int, process_time: int, sequence, time, gap: list[int], job: int, operation: int):
    start_time = -1
    end_time = -1
    for j in range(len(gap)):
        if process_time <= gap[j]:
            if j == target:
                start_time = last_operation_finish_time
                end_time = start_time + process_time
            else:
                start_time = time[j - 1][1]
                end_time = start_time + process_time
            sequence.insert(j, (job, operation))
            time.insert(j, [start_time, end_time])
            break
        if j == len(gap) - 1:
            start_time = time[len(gap) - 1][1]
            end_time = start_time + process_time
            sequence.append((job, operation))
            time.append([start_time, end_time])
    return [start_time, end_time]


def _insert_gap_inner(process_time: int, sequence, time, gap: list[int], job: int, operation: int):
    start_time = -1
    end_time = -1
    for j in range(len(gap)):
        if process_time <= gap[j]:
            start_time = time[j - 1][1]
            end_time = start_time + process_time
            sequence.insert(j, (job, operation))
            time.insert(j, [start_time, end_time])
            break
        if j == len(gap) - 1:
            start_time = time[len(gap) - 1][1]
            end_time = start_time + process_time
            sequence.append((job, operation))
            time.append([start_time, end_time])
    return [start_time, end_time]


def _solve_makespan(job_start_and_end_time) -> int:
    makespan = -1
    for job_times in job_start_and_end_time:
        temp = job_times[-1][1]
        if temp > makespan:
            makespan = temp
    return makespan
