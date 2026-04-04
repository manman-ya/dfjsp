from __future__ import annotations

from typing import Dict

from .models import Operation, PathInfo
from .tabu_search import Move


def estimate(move_type: Move, L_0Tov: dict[Operation, PathInfo], L_uTon: dict[Operation, PathInfo],
             operations: list[Operation], data) -> int:
    estimate_value = -2**31
    if move_type == Move.uTov:
        lam_utoV_0W = lambda_UtoV_0W(L_0Tov, operations[0], operations[1], data)
        lam_utoV_WN = lambda_UtoV_WN(L_uTon, operations[0], operations[1], data)
        for operation in lam_utoV_0W:
            new_estimate_value = lam_utoV_0W.get(operation, 0) + lam_utoV_WN.get(operation, 0)
            if new_estimate_value > estimate_value:
                estimate_value = new_estimate_value
    elif move_type == Move.vTou:
        lam_VtoU_0W = lambda_VtoU_0W(L_0Tov, operations[0], operations[1], data)
        lam_VtoU_WN = lambda_VtoU_WN(L_uTon, operations[0], operations[1], data)
        for operation in lam_VtoU_0W:
            new_estimate_value = lam_VtoU_0W.get(operation, 0) + lam_VtoU_WN.get(operation, 0)
            if new_estimate_value > estimate_value:
                estimate_value = new_estimate_value
    elif move_type == Move.innerTou:
        lam_innerToU_OW = lambda_VtoU_0W(L_0Tov, operations[0], operations[1], data)
        lam_innerToU_WN = lambda_VtoU_WN(L_uTon, operations[0], operations[1], data)
        for operation in lam_innerToU_OW:
            new_estimate_value = lam_innerToU_OW.get(operation, 0) + lam_innerToU_WN.get(operation, 0)
            if new_estimate_value > estimate_value:
                estimate_value = new_estimate_value
    elif move_type == Move.innerTov:
        lam_innerToV_OW = lambda_UtoV_0W(L_0Tov, operations[0], operations[1], data)
        lam_innerToV_WN = lambda_UtoV_WN(L_uTon, operations[0], operations[1], data)
        for operation in lam_innerToV_OW:
            new_estimate_value = lam_innerToV_OW.get(operation, 0) + lam_innerToV_WN.get(operation, 0)
            if new_estimate_value > estimate_value:
                estimate_value = new_estimate_value
    return estimate_value


def lambda_UtoV_0W(L_0Tov: dict[Operation, PathInfo], u: Operation, v: Operation, data) -> dict[Operation, int]:
    result_map: dict[Operation, int] = {}
    if u.ms == v:
        if u.machine_location == 0:
            jp_v = v.jp
            if jp_v is None:
                lambda_value = 0
            else:
                lambda_value = _value_of(L_0Tov, jp_v, data)
        else:
            jp_v = v.jp
            compared_value_1 = 0 if jp_v is None else _value_of(L_0Tov, jp_v, data)
            mp_u = u.mp
            compared_value_2 = _value_of(L_0Tov, mp_u, data)
            lambda_value = max(compared_value_1, compared_value_2)
        result_map[v] = lambda_value
    else:
        l1 = u.ms
        assert l1 is not None
        if u.machine_location == 0:
            jp_l1 = l1.jp
            if jp_l1 is None:
                lambda_value = 0
            else:
                lambda_value = _value_of(L_0Tov, jp_l1, data)
        else:
            jp_l1 = l1.jp
            compared_value_1 = 0 if jp_l1 is None else _value_of(L_0Tov, jp_l1, data)
            mp_u = u.mp
            compared_value_2 = _value_of(L_0Tov, mp_u, data)
            lambda_value = max(compared_value_1, compared_value_2)
        result_map[l1] = lambda_value

        w = l1.ms
        while w != v.ms:
            if w is None:
                break
            if w.jp is None:
                lambda_value = _rm(result_map, w.mp, data) + _pt(data, w.mp)
            else:
                jp_w = w.jp
                compared_value_1 = _value_of(L_0Tov, jp_w, data)
                compared_value_2 = _rm(result_map, w.mp, data) + _pt(data, w.mp)
                lambda_value = max(compared_value_1, compared_value_2)
            result_map[w] = lambda_value
            w = w.ms

    if u.jp is None:
        lambda_u = _rm(result_map, v, data) + _pt(data, v)
    else:
        jp_u = u.jp
        compared_value_1 = _value_of(L_0Tov, jp_u, data)
        compared_value_2 = _rm(result_map, v, data) + _pt(data, v)
        lambda_u = max(compared_value_1, compared_value_2)
    result_map[u] = lambda_u
    return result_map


def lambda_UtoV_WN(L_uTon: dict[Operation, PathInfo], u: Operation, v: Operation, data) -> dict[Operation, int]:
    result_map: dict[Operation, int] = {}

    if v.ms is None:
        if u.js is None:
            lambda_un = _pt(data, u)
        else:
            lambda_un = _value_of(L_uTon, u.js, data) + _pt(data, u)
    else:
        compared_value_1 = 0 if u.js is None else _value_of(L_uTon, u.js, data)
        compared_value_2 = _value_of(L_uTon, v.ms, data)
        lambda_un = _pt(data, u) + max(compared_value_1, compared_value_2)
    result_map[u] = lambda_un

    if v.js is None:
        lambda_vn = _pt(data, v) + _rm(result_map, u, data)
    else:
        compared_value_1 = _value_of(L_uTon, v.js, data)
        compared_value_2 = _rm(result_map, u, data)
        lambda_vn = _pt(data, v) + max(compared_value_1, compared_value_2)
    result_map[v] = lambda_vn

    w = v.mp
    while w != u:
        if w is None:
            break
        if w.js is None:
            lambda_wn = _pt(data, w) + _rm(result_map, w.ms, data)
        else:
            compared_value_1 = _value_of(L_uTon, w.js, data)
            compared_value_2 = _rm(result_map, w.ms, data)
            lambda_wn = _pt(data, w) + max(compared_value_1, compared_value_2)
        result_map[w] = lambda_wn
        w = w.mp

    return result_map


def lambda_VtoU_0W(L_0Tov: dict[Operation, PathInfo], v: Operation, u: Operation, data) -> dict[Operation, int]:
    result_map: dict[Operation, int] = {}

    if u.mp is None:
        if v.jp is None:
            lambda_v = 0
        else:
            lambda_v = _value_of(L_0Tov, v.jp, data)
    else:
        compared_value_1 = 0 if v.jp is None else _value_of(L_0Tov, v.jp, data)
        mp_u = u.mp
        compared_value_2 = _value_of(L_0Tov, mp_u, data)
        lambda_v = max(compared_value_1, compared_value_2)
    result_map[v] = lambda_v

    if u.jp is None:
        lambda_u = _rm(result_map, v, data) + _pt(data, v)
    else:
        jp_u = u.jp
        compared_value_1 = _value_of(L_0Tov, jp_u, data)
        compared_value_2 = _rm(result_map, v, data) + _pt(data, v)
        lambda_u = max(compared_value_1, compared_value_2)
    result_map[u] = lambda_u

    w = u.ms
    while w != v:
        if w is None:
            break
        if w.jp is None:
            mp_w = w.mp
            lambda_w = _rm(result_map, mp_w, data) + _pt(data, mp_w)
        else:
            jp_w = w.jp
            mp_w = w.mp
            compared_value_1 = _value_of(L_0Tov, jp_w, data)
            compared_value_2 = _rm(result_map, mp_w, data) + _pt(data, mp_w)
            lambda_w = max(compared_value_1, compared_value_2)
        result_map[w] = lambda_w
        w = w.ms

    return result_map


def lambda_VtoU_WN(L_uTon: dict[Operation, PathInfo], v: Operation, u: Operation, data) -> dict[Operation, int]:
    result_map: dict[Operation, int] = {}

    if u.ms == v:
        if v.ms is None:
            if u.js is None:
                lambda_un = _pt(data, u)
            else:
                lambda_un = _pt(data, u) + _value_of(L_uTon, u.js, data)
        else:
            if u.js is None:
                lambda_un = _pt(data, u) + _value_of(L_uTon, v.ms, data)
            else:
                compared_value_1 = _value_of(L_uTon, u.js, data)
                compared_value_2 = _value_of(L_uTon, v.ms, data)
                lambda_un = _pt(data, u) + max(compared_value_1, compared_value_2)
        result_map[u] = lambda_un
    else:
        lk = v.mp
        if v.ms is None:
            if lk.js is None:
                lambda_lk = _pt(data, lk)
            else:
                lambda_lk = _pt(data, lk) + _value_of(L_uTon, lk.js, data)
        else:
            if lk.js is None:
                lambda_lk = _pt(data, lk) + _value_of(L_uTon, v.ms, data)
            else:
                compared_value_1 = _value_of(L_uTon, lk.js, data)
                compared_value_2 = _value_of(L_uTon, v.ms, data)
                lambda_lk = _pt(data, lk) + max(compared_value_1, compared_value_2)
        result_map[lk] = lambda_lk

        w = lk.mp
        while w != u.mp:
            if w is None:
                break
            if w.js is None:
                lambda_w = _pt(data, w) + _rm(result_map, w.ms, data)
            else:
                compared_value_1 = _value_of(L_uTon, w.js, data)
                compared_value_2 = _rm(result_map, w.ms, data)
                lambda_w = _pt(data, w) + max(compared_value_1, compared_value_2)
            result_map[w] = lambda_w
            w = w.mp

    if v.js is None:
        lambda_vn = _pt(data, v) + _rm(result_map, u, data)
    else:
        compared_value_1 = _value_of(L_uTon, v.js, data)
        compared_value_2 = _rm(result_map, u, data)
        lambda_vn = _pt(data, v) + max(compared_value_1, compared_value_2)
    result_map[v] = lambda_vn
    return result_map


def estimate_change_machine(x: Operation, machine: int, u: Operation | None, v: Operation | None,
                            L_0Tov: dict[Operation, PathInfo], L_uTon: dict[Operation, PathInfo], data) -> int:
    jp_x = x.jp
    r_x = 0
    if jp_x is not None:
        r_x = _value_of(L_0Tov, jp_x, data)
    if u is not None:
        temp = _value_of(L_0Tov, u, data)
        if temp > r_x:
            r_x = temp

    js_x = x.js
    q_x = 0
    if js_x is not None:
        q_x = _value_of(L_uTon, js_x, data)
    if v is not None:
        temp = _value_of(L_uTon, v, data)
        if temp > q_x:
            q_x = temp

    p_x = 0
    for i, selected_machine in enumerate(data.process_machine[x.job][x.operation_num]):
        if selected_machine == machine:
            p_x = data.process_time[x.job][x.operation_num][i]
            break

    return r_x + p_x + q_x


def get_accumlated_fitness(pop) -> list[float]:
    accum_fitness = [0.0 for _ in range(len(pop))]
    accum_fitness[0] = 1 / max(pop[0].fitness_arr)
    for i in range(1, len(accum_fitness)):
        accum_fitness[i] = accum_fitness[i - 1] + 1 / max(pop[i].fitness_arr)
    total = accum_fitness[-1]
    for i in range(len(accum_fitness)):
        accum_fitness[i] /= total
    return accum_fitness


def _value_of(path_map: dict[Operation, PathInfo], operation: Operation, data) -> int:
    return path_map[operation].total_value + _pt(data, operation)


def _pt(data, operation: Operation) -> int:
    return data.process_time[operation.job][operation.operation_num][operation.machine_index]


def _rm(result_map: dict[Operation, int], operation: Operation | None, data) -> int:
    if operation is None:
        return 0
    return result_map.get(operation, 0)
