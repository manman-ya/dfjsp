from __future__ import annotations

from collections import defaultdict
from enum import Enum
from typing import Any

from .models import ChangedMachine, Operation, PathInfo
from .utils import RNG, move as utils_move, move_machine as utils_move_machine


class Move(Enum):
    uTov = "uTov"
    vTou = "vTou"
    innerTou = "innerTou"
    innerTov = "innerTov"


class TabuSearch:
    def __init__(self, tabu_len: int, operation_arr: list[list[Operation]], job_list: list[int], data: Any) -> None:
        self.tabu_len = tabu_len
        self.operation_arr = operation_arr
        self.job_list = job_list
        self.data = data

        self.L_0Tov: dict[Operation, PathInfo] = {}
        self.L_uTon: dict[Operation, PathInfo] = {}
        self.path_fitness: int = 0
        self.complete_critical_path: list[Operation] = []
        self.first_operation_on_machine: list[Operation | None] = [None for _ in range(data.machine_count)]
        self.last_operation_on_machine: list[Operation | None] = [None for _ in range(data.machine_count)]
        self.move_size: int = -1

        self._l_0_tov()
        self._l_u_ton()

    def _l_0_tov(self) -> None:
        self.L_0Tov = {}
        job_count = len(self.job_list)
        decoded_operation_index = [0 for _ in range(self.data.job_count)]
        decoded_count = 0
        total_operation = sum(self.data.operation_count[job] for job in self.job_list)

        while decoded_count < total_operation:
            progressed = False
            for job_index in range(job_count):
                job = self.job_list[job_index]
                if decoded_operation_index[job] >= self.data.operation_count[job]:
                    continue
                current_operation = self.operation_arr[job][decoded_operation_index[job]]
                current_machine = self.data.process_machine[current_operation.job][current_operation.operation_num][current_operation.machine_index]
                if current_operation.mp is None:
                    jp = current_operation.jp
                    if jp is None:
                        value = 0
                    else:
                        value = self.L_0Tov[jp].total_value + self._pt(jp)
                    self.L_0Tov[current_operation] = PathInfo(value, None)
                    decoded_operation_index[job] += 1
                    decoded_count += 1
                    progressed = True
                    if self.first_operation_on_machine[current_machine] is None:
                        self.first_operation_on_machine[current_machine] = current_operation
                    continue

                mp = current_operation.mp
                if mp not in self.L_0Tov:
                    continue
                jp = current_operation.jp
                if jp is None:
                    value = self.L_0Tov[mp].total_value + self._pt(mp)
                else:
                    value_mp = self.L_0Tov[mp].total_value + self._pt(mp)
                    value_jp = self.L_0Tov[jp].total_value + self._pt(jp)
                    value = max(value_mp, value_jp)
                self.L_0Tov[current_operation] = PathInfo(value, None)
                decoded_operation_index[job] += 1
                decoded_count += 1
                progressed = True
                if self.first_operation_on_machine[current_machine] is None:
                    self.first_operation_on_machine[current_machine] = current_operation
            if not progressed:
                raise RuntimeError(
                    "TabuSearch._l_0_tov deadlock: no operation decoded in one pass. "
                    "Likely machine-chain dependency corruption."
                )

        first_job = self.job_list[0]
        last_operation = self.operation_arr[first_job][self.data.operation_count[first_job] - 1]
        self.path_fitness = self.L_0Tov[last_operation].total_value + self._pt(last_operation)

        for job in self.job_list[1:]:
            current_last = self.operation_arr[job][self.data.operation_count[job] - 1]
            current_value = self.L_0Tov[current_last].total_value + self._pt(current_last)
            if current_value > self.path_fitness:
                self.path_fitness = current_value
                last_operation = current_last

        current_op: Operation | None = last_operation
        self.complete_critical_path = [current_op]
        while self.L_0Tov[current_op].total_value != 0:
            mp = current_op.mp
            operation_start_time = self.L_0Tov[current_op].total_value
            mp_end_time = -1 if mp is None else self.L_0Tov[mp].total_value + self._pt(mp)
            if operation_start_time == mp_end_time:
                self.complete_critical_path.insert(0, mp)
                current_op = mp
            else:
                jp = current_op.jp
                self.complete_critical_path.insert(0, jp)
                current_op = jp

    def _l_u_ton(self) -> None:
        self.L_uTon = {}
        job_count = len(self.job_list)
        decoded_operation_index = [self.data.operation_count[i] - 1 for i in range(self.data.job_count)]
        decoded_count = 0
        total_operation = sum(self.data.operation_count[job] for job in self.job_list)

        while decoded_count < total_operation:
            progressed = False
            for job_index in range(job_count):
                job = self.job_list[job_index]
                if decoded_operation_index[job] < 0:
                    continue
                current_operation = self.operation_arr[job][decoded_operation_index[job]]
                current_machine = self.data.process_machine[current_operation.job][current_operation.operation_num][current_operation.machine_index]
                if current_operation.ms is None:
                    js = current_operation.js
                    if js is None:
                        value = self._pt(current_operation)
                    else:
                        value = self.L_uTon[js].total_value + self._pt(current_operation)
                    self.L_uTon[current_operation] = PathInfo(value, None)
                    decoded_operation_index[job] -= 1
                    decoded_count += 1
                    progressed = True
                    if self.last_operation_on_machine[current_machine] is None:
                        self.last_operation_on_machine[current_machine] = current_operation
                    continue

                ms = current_operation.ms
                if ms not in self.L_uTon:
                    continue
                js = current_operation.js
                if js is None:
                    value = self.L_uTon[ms].total_value + self._pt(current_operation)
                else:
                    value = max(self.L_uTon[ms].total_value, self.L_uTon[js].total_value) + self._pt(current_operation)
                self.L_uTon[current_operation] = PathInfo(value, None)
                decoded_operation_index[job] -= 1
                decoded_count += 1
                progressed = True
                if self.last_operation_on_machine[current_machine] is None:
                    self.last_operation_on_machine[current_machine] = current_operation
            if not progressed:
                raise RuntimeError(
                    "TabuSearch._l_u_ton deadlock: no operation decoded in one pass. "
                    "Likely machine-chain dependency corruption."
                )

    def critical_path(self, data: Any) -> list[list[Operation]]:
        critical_path: list[list[Operation]] = []
        operation_block: list[Operation] = []
        first_operation = self.complete_critical_path[0]
        operation_block.append(first_operation)
        critical_path.append(operation_block)
        current_machine = data.process_machine[first_operation.job][first_operation.operation_num][first_operation.machine_index]
        for operation in self.complete_critical_path[1:]:
            machine = data.process_machine[operation.job][operation.operation_num][operation.machine_index]
            if current_machine == machine:
                operation_block.append(operation)
            else:
                current_machine = machine
                operation_block = [operation]
                critical_path.append(operation_block)
        return critical_path

    def feasible_move(self, data: Any) -> dict[Move, list[list[Operation]]]:
        critical_path = self.critical_path(data)
        move_map: dict[Move, list[list[Operation]]] = {move: [] for move in Move}
        self.move_size = 0

        for operation_list in critical_path:
            is_first = operation_list is critical_path[0]
            is_last = operation_list is critical_path[-1]

            if is_first:
                if len(operation_list) == 1:
                    continue
                if len(operation_list) == 2:
                    move_map[Move.uTov].append([operation_list[0], operation_list[-1]])
                elif len(operation_list) == 3:
                    u = operation_list[0]
                    v = operation_list[-1]
                    if self._satisfy_u_to_v(u, v, data):
                        move_map[Move.uTov].append([u, v])
                    move_map[Move.vTou].append([v, operation_list[1]])
                    if self._satisfy_v_to_u(v, u, data):
                        move_map[Move.vTou].append([v, u])
                else:
                    u_tov_u = operation_list[0]
                    u_tov_v = operation_list[-1]
                    if self._satisfy_u_to_v(u_tov_u, u_tov_v, data):
                        move_map[Move.uTov].append([u_tov_u, u_tov_v])

                    v_tou_v = operation_list[-1]
                    for candidate in operation_list:
                        if candidate == v_tou_v.mp:
                            move_map[Move.vTou].append([v_tou_v, candidate])
                            break
                        if self._satisfy_v_to_u(v_tou_v, candidate, data):
                            move_map[Move.vTou].append([v_tou_v, candidate])

                    inner_to_v = move_map[Move.innerTov]
                    for i in range(1, len(operation_list) - 2):
                        inner = operation_list[i]
                        if self._satisfy_u_to_v(inner, operation_list[-1], data):
                            inner_to_v.append([inner, operation_list[-1]])
                continue

            if is_last:
                if len(operation_list) == 1:
                    continue
                if len(operation_list) == 2:
                    move_map[Move.uTov].append([operation_list[0], operation_list[-1]])
                elif len(operation_list) == 3:
                    u = operation_list[0]
                    v = operation_list[-1]
                    move_map[Move.uTov].append([u, operation_list[1]])
                    if self._satisfy_u_to_v(u, v, data):
                        move_map[Move.uTov].append([u, v])
                    if self._satisfy_v_to_u(v, u, data):
                        move_map[Move.vTou].append([v, u])
                else:
                    iterator = iter(operation_list)
                    u_tov_u = next(iterator)
                    u_tov_msu = next(iterator)
                    move_map[Move.uTov].append([u_tov_u, u_tov_msu])
                    for u_tov_v in iterator:
                        if self._satisfy_u_to_v(u_tov_u, u_tov_v, data):
                            move_map[Move.uTov].append([u_tov_u, u_tov_v])

                    v_tou_v = operation_list[-1]
                    v_tou_u = operation_list[0]
                    if self._satisfy_v_to_u(v_tou_v, v_tou_u, data):
                        move_map[Move.vTou].append([v_tou_v, v_tou_u])

                    inner_to_u = move_map[Move.innerTou]
                    for i in range(2, len(operation_list) - 1):
                        inner = operation_list[i]
                        if self._satisfy_v_to_u(inner, operation_list[0], data):
                            inner_to_u.append([inner, operation_list[0]])
                continue

            if len(operation_list) == 1:
                continue
            if len(operation_list) == 2:
                move_map[Move.uTov].append([operation_list[0], operation_list[-1]])
            elif len(operation_list) == 3:
                u = operation_list[0]
                v = operation_list[-1]
                move_map[Move.uTov].append([u, operation_list[1]])
                if self._satisfy_u_to_v(u, v, data):
                    move_map[Move.uTov].append([u, v])
                move_map[Move.vTou].append([v, operation_list[1]])
                if self._satisfy_v_to_u(v, u, data):
                    move_map[Move.vTou].append([v, u])
            else:
                iterator_u = iter(operation_list)
                u_tov_u = next(iterator_u)
                u_tov_msu = next(iterator_u)
                move_map[Move.uTov].append([u_tov_u, u_tov_msu])
                for u_tov_v in iterator_u:
                    if self._satisfy_u_to_v(u_tov_u, u_tov_v, data):
                        move_map[Move.uTov].append([u_tov_u, u_tov_v])

                v_tou_v = operation_list[-1]
                iterator_v = iter(operation_list)
                while True:
                    try:
                        v_tou_u = next(iterator_v)
                    except StopIteration:
                        break
                    if v_tou_u == v_tou_v.mp:
                        move_map[Move.vTou].append([v_tou_v, v_tou_u])
                        break
                    if self._satisfy_v_to_u(v_tou_v, v_tou_u, data):
                        move_map[Move.vTou].append([v_tou_v, v_tou_u])

                inner_to_u = move_map[Move.innerTou]
                inner_to_v = move_map[Move.innerTov]
                for i in range(1, len(operation_list) - 1):
                    inner = operation_list[i]
                    inner_u = operation_list[0]
                    inner_v = operation_list[-1]
                    if i == 1:
                        if self._satisfy_u_to_v(inner, inner_v, data):
                            inner_to_v.append([inner, inner_v])
                    elif i == len(operation_list) - 2:
                        if self._satisfy_v_to_u(inner, inner_u, data):
                            inner_to_u.append([inner, inner_u])
                    else:
                        if self._satisfy_u_to_v(inner, inner_v, data):
                            inner_to_v.append([inner, inner_v])
                        if self._satisfy_v_to_u(inner, inner_u, data):
                            inner_to_u.append([inner, inner_u])

        for move in Move:
            operations = move_map[move]
            operations[:] = [
                next_move for next_move in operations
                if not (
                    next_move[0].job == next_move[1].job
                    and ((next_move[0].ms == next_move[1]) or (next_move[1].ms == next_move[0]))
                )
            ]
            self.move_size += len(operations)
        return move_map

    def feasible_machine_move(self, data: Any) -> dict[Operation, ChangedMachine]:
        machine_move_map: dict[Operation, ChangedMachine] = {}
        for operation in self.complete_critical_path:
            machine_list = data.process_machine[operation.job][operation.operation_num]
            if len(machine_list) == 1:
                continue

            changed_machines = [0 for _ in range(len(machine_list) - 1)]
            changed_locations: list[tuple[Operation | None, Operation | None] | None] = [None for _ in range(len(changed_machines))]
            current_machine_index = 0
            current_machine = data.process_machine[operation.job][operation.operation_num][operation.machine_index]

            for machine in machine_list:
                if machine == current_machine:
                    continue

                rk: list[Operation] = []
                jp_v = operation.jp
                sv_ = 0
                if jp_v is not None:
                    sv_ = self.L_0Tov[jp_v].total_value + self._pt(jp_v)

                current_operation = self.first_operation_on_machine[machine]
                visited_forward_scan: set[Operation] = set()
                while current_operation is not None:
                    if current_operation in visited_forward_scan:
                        raise RuntimeError("Cycle detected while scanning machine chain (forward)")
                    visited_forward_scan.add(current_operation)
                    sx = self.L_0Tov[current_operation].total_value
                    px = self._pt(current_operation)
                    if sx + px > sv_:
                        break
                    current_operation = current_operation.ms
                visited_forward_collect: set[Operation] = set()
                while current_operation is not None:
                    if current_operation in visited_forward_collect:
                        break
                    visited_forward_collect.add(current_operation)
                    rk.append(current_operation)
                    current_operation = current_operation.ms

                lk: list[Operation] = []
                js_v = operation.js
                tv_ = 0
                if js_v is not None:
                    tv_ = self.L_uTon[js_v].total_value

                current_operation = self.last_operation_on_machine[machine]
                visited_backward_scan: set[Operation] = set()
                while current_operation is not None:
                    if current_operation in visited_backward_scan:
                        raise RuntimeError("Cycle detected while scanning machine chain (backward)")
                    visited_backward_scan.add(current_operation)
                    tx_plus_px = self.L_uTon[current_operation].total_value
                    if tx_plus_px > tv_:
                        break
                    current_operation = current_operation.mp
                visited_backward_collect: set[Operation] = set()
                while current_operation is not None:
                    if current_operation in visited_backward_collect:
                        break
                    visited_backward_collect.add(current_operation)
                    lk.append(current_operation)
                    current_operation = current_operation.mp
                lk.reverse()

                insert_operation_list: list[Operation] = []
                intersection = [op for op in lk if op in rk]
                if not intersection:
                    curr_op = self.first_operation_on_machine[machine]
                    if lk:
                        curr_op = lk[-1].ms
                    if not rk:
                        visited_insert: set[Operation] = set()
                        while curr_op is not None:
                            if curr_op in visited_insert:
                                raise RuntimeError("Cycle detected while collecting insert candidates")
                            visited_insert.add(curr_op)
                            insert_operation_list.append(curr_op)
                            curr_op = curr_op.ms
                    else:
                        visited_insert = set()
                        while curr_op is not rk[0]:
                            if curr_op is None:
                                break
                            if curr_op in visited_insert:
                                raise RuntimeError("Cycle detected while collecting bounded insert candidates")
                            visited_insert.add(curr_op)
                            insert_operation_list.append(curr_op)
                            curr_op = curr_op.ms
                else:
                    insert_operation_list = intersection

                changed_machines[current_machine_index] = machine
                if insert_operation_list:
                    changed_locations[current_machine_index] = (insert_operation_list[0], insert_operation_list[-1])
                else:
                    changed_locations[current_machine_index] = None
                current_machine_index += 1

            machine_move_map[operation] = ChangedMachine(changed_machines, changed_locations)
        return machine_move_map

    def move(self, move_type: Move, move: list[Operation]) -> None:
        utils_move(move_type, move)

    def move_machine(self, insert_op: Operation, machine: int, u: Operation | None, v: Operation | None, data: Any) -> None:
        utils_move_machine(insert_op, machine, u, v, data)

    def _satisfy_u_to_v(self, u: Operation, v: Operation, data: Any) -> bool:
        l_v_ton = self.L_uTon[v].total_value
        if u.js is None:
            l_jsu_ton = -(10**18)
        else:
            l_jsu_ton = self.L_uTon[u.js].total_value - self._pt(u.js)
        return l_v_ton > l_jsu_ton

    def _satisfy_v_to_u(self, v: Operation, u: Operation, data: Any) -> bool:
        l_0_tou = self.L_0Tov[u].total_value
        jp_v = v.jp
        compared_value = -(10**18) if jp_v is None else self.L_0Tov[jp_v].total_value
        return l_0_tou + self._pt(u) > compared_value

    def _pt(self, operation: Operation) -> int:
        return self.data.process_time[operation.job][operation.operation_num][operation.machine_index]

    def getL_0Tov(self):
        return self.L_0Tov

    def getL_uTon(self):
        return self.L_uTon

    def getPathFitness(self):
        return self.path_fitness

    def getCompleteCriticalPath(self):
        return self.complete_critical_path

    def getMoveSize(self):
        return self.move_size

    def getFirstOperationOnMachine(self):
        return self.first_operation_on_machine

    def getLastOperationOnMachine(self):
        return self.last_operation_on_machine
