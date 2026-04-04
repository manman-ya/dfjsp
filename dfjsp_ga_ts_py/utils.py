from __future__ import annotations

import random
from typing import Iterable, Sequence, TypeVar

T = TypeVar("T")

RNG = random.Random()


def seed(value: int | None) -> None:
    RNG.seed(value)


def shuffle(arr: list[T]) -> None:
    for i in range(len(arr), 0, -1):
        rand_index = RNG.randrange(i)
        exchange(arr, rand_index, i - 1)


def exchange(arr: list[T], i: int, j: int) -> None:
    arr[i], arr[j] = arr[j], arr[i]


def copy_2d_arr(arr: list[list[int]]) -> list[list[int]]:
    return [row.copy() for row in arr]


def copy_3d_arr(arr: list[list[list[int]]]) -> list[list[list[int]]]:
    return [[inner.copy() for inner in row] for row in arr]


def random_choice(seq: Sequence[T]) -> T:
    return seq[RNG.randrange(len(seq))]


def _clone_operation_arr(operation_arr, data):
    from .models import Operation

    cloned = [[Operation(op.job, op.operation_num) for op in row] for row in operation_arr]
    for job, row in enumerate(operation_arr):
        for op_num, op in enumerate(row):
            clone = cloned[job][op_num]
            clone.machine_index = op.machine_index
            clone.machine_location = op.machine_location
    for job, row in enumerate(operation_arr):
        for op_num, op in enumerate(row):
            op = operation_arr[job][op_num]
            clone = cloned[job][op_num]
            if op.jp is not None:
                clone.jp = cloned[op.jp.job][op.jp.operation_num]
            if op.js is not None:
                clone.js = cloned[op.js.job][op.js.operation_num]
            if op.mp is not None:
                clone.mp = cloned[op.mp.job][op.mp.operation_num]
            if op.ms is not None:
                clone.ms = cloned[op.ms.job][op.ms.operation_num]
    return cloned


def move(move_type, move):
    from .tabu_search import Move

    if move_type == Move.innerTov:
        _move_inner_to_v(move[0], move[1])
    elif move_type == Move.innerTou:
        _move_inner_to_u(move[0], move[1])
    elif move_type == Move.uTov:
        _move_u_to_v(move[0], move[1])
    elif move_type == Move.vTou:
        _move_v_to_u(move[0], move[1])


def move_back(move_type, move):
    from .tabu_search import Move

    if move_type == Move.innerTov:
        _move_back_inner_to_v(move[0], move[1])
    elif move_type == Move.innerTou:
        _move_back_inner_to_u(move[0], move[1])
    elif move_type == Move.uTov:
        _move_back_u_to_v(move[0], move[1])
    elif move_type == Move.vTou:
        _move_back_v_to_u(move[0], move[1])


def is_forbid(operation_arr, move_type, move_item, tabu_table, data) -> bool:
    cloned = _clone_operation_arr(operation_arr, data)
    move(move_type, [cloned[move_item[0].job][move_item[0].operation_num], cloned[move_item[1].job][move_item[1].operation_num]])
    for tabu in tabu_table:
        operations = tabu.operation_arr
        locations = tabu.location_arr
        tabu_machine = tabu.machine
        matched = True
        for i, tabu_operation in enumerate(operations):
            operation = cloned[tabu_operation.job][tabu_operation.operation_num]
            machine = data.process_machine[operation.job][operation.operation_num][operation.machine_index]
            location = operation.machine_location
            if tabu_machine != machine or locations[i] != location:
                matched = False
                break
        if matched:
            return True
    return False


def is_forbid_machine(insert_op, insert_machine, u, v, tabu_table, operation_arr, data) -> bool:
    cloned = _clone_operation_arr(operation_arr, data)
    insert_clone = cloned[insert_op.job][insert_op.operation_num]
    u_clone = None if u is None else cloned[u.job][u.operation_num]
    v_clone = None if v is None else cloned[v.job][v.operation_num]
    move_machine(insert_clone, insert_machine, u_clone, v_clone, data)
    for tabu in tabu_table:
        operations = tabu.operation_arr
        locations = tabu.location_arr
        tabu_machine = tabu.machine
        matched = True
        for i, tabu_operation in enumerate(operations):
            operation = cloned[tabu_operation.job][tabu_operation.operation_num]
            machine = data.process_machine[operation.job][operation.operation_num][operation.machine_index]
            location = operation.machine_location
            if tabu_machine != machine or locations[i] != location:
                matched = False
                break
        if matched:
            return True
    return False


def move_machine(insert_op, insert_machine, u, v, data):
    if u is insert_op or v is insert_op:
        return

    mp_op = insert_op.mp
    ms_op = insert_op.ms

    if u is not None:
        u.ms = insert_op
        insert_op.mp = u
        insert_op.machine_location = u.machine_location + 1
    else:
        insert_op.mp = None
        insert_op.machine_location = 0

    if v is not None:
        v.mp = insert_op
        insert_op.ms = v
        cur = v
        visited: set = set()
        while cur is not None and cur not in visited:
            visited.add(cur)
            cur.machine_location += 1
            cur = cur.ms
    else:
        insert_op.ms = None

    if mp_op is not None:
        mp_op.ms = ms_op
    if ms_op is not None:
        ms_op.mp = mp_op
        cur = ms_op
        visited: set = set()
        while cur is not None and cur not in visited:
            visited.add(cur)
            cur.machine_location -= 1
            cur = cur.ms

    for i, machine in enumerate(data.process_machine[insert_op.job][insert_op.operation_num]):
        if insert_machine == machine:
            insert_op.machine_index = i
            return
    insert_op.machine_index = -1


def move_machine_back(insert_op, old_machine_index, old_mp, old_ms, u, v):
    if old_mp is not None:
        insert_op.machine_location = old_mp.machine_location + 1
    else:
        insert_op.machine_location = 0

    if old_ms is not None:
        cur = old_ms
        while cur is not None:
            cur.machine_location += 1
            cur = cur.ms

    if v is not None:
        cur = v
        while cur is not None:
            cur.machine_location -= 1
            cur = cur.ms

    insert_op.machine_index = old_machine_index
    insert_op.mp = old_mp
    insert_op.ms = old_ms
    if old_mp is not None:
        old_mp.ms = insert_op
    if old_ms is not None:
        old_ms.mp = insert_op


def _move_inner_to_v(inner, v):
    inner.machine_location = v.machine_location
    current_operation = inner.ms
    while current_operation != v.ms:
        current_operation.machine_location -= 1
        current_operation = current_operation.ms

    if inner.mp is not None:
        inner.mp.ms = inner.ms
    inner.ms.mp = inner.mp
    inner.ms = v.ms
    if v.ms is not None:
        v.ms.mp = inner
    v.ms = inner
    inner.mp = v


def _move_u_to_v(u, v):
    u.machine_location = v.machine_location
    current_operation = u.ms
    while current_operation != v.ms:
        current_operation.machine_location -= 1
        current_operation = current_operation.ms

    if u.mp is not None:
        u.mp.ms = u.ms
    u.ms.mp = u.mp
    u.ms = v.ms
    if v.ms is not None:
        v.ms.mp = u
    v.ms = u
    u.mp = v


def _move_v_to_u(v, u):
    v.machine_location = u.machine_location
    current_operation = u
    while current_operation != v:
        current_operation.machine_location += 1
        current_operation = current_operation.ms

    v.mp.ms = v.ms
    if v.ms is not None:
        v.ms.mp = v.mp
    if u.mp is not None:
        u.mp.ms = v
    v.mp = u.mp
    u.mp = v
    v.ms = u


def _move_inner_to_u(inner, u):
    inner.machine_location = u.machine_location
    current_operation = u
    while current_operation != inner:
        current_operation.machine_location += 1
        current_operation = current_operation.ms

    inner.mp.ms = inner.ms
    if inner.ms is not None:
        inner.ms.mp = inner.mp
    if u.mp is not None:
        u.mp.ms = inner
    inner.mp = u.mp
    u.mp = inner
    inner.ms = u


def _move_back_inner_to_v(inner, v):
    inner.machine_location = inner.ms.machine_location
    current_operation = inner.ms
    while current_operation != v.ms:
        current_operation.machine_location += 1
        current_operation = current_operation.ms


def _move_back_inner_to_u(inner, u):
    inner.machine_location = inner.mp.machine_location
    current_operation = u
    while current_operation != inner:
        current_operation.machine_location -= 1
        current_operation = current_operation.ms


def _move_back_u_to_v(u, v):
    u.machine_location = u.ms.machine_location
    current_operation = u.ms
    while current_operation != v.ms:
        current_operation.machine_location += 1
        current_operation = current_operation.ms


def _move_back_v_to_u(v, u):
    v.machine_location = v.mp.machine_location
    current_operation = u
    while current_operation != v:
        current_operation.machine_location -= 1
        current_operation = current_operation.ms
