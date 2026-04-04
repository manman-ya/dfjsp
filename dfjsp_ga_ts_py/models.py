from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .data import Data


@dataclass(eq=False)
class Operation:
    job: int
    operation_num: int
    machine_index: int = -1
    machine_location: int = 0
    js: Operation | None = None
    jp: Operation | None = None
    ms: Operation | None = None
    mp: Operation | None = None

    def __hash__(self) -> int:
        return hash((self.job, self.operation_num))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Operation):
            return False
        return (self.job, self.operation_num) == (other.job, other.operation_num)

    def __repr__(self) -> str:
        return f"Operation({self.job}, {self.operation_num})"


@dataclass
class PathInfo:
    total_value: int
    edge_infos: list[Operation] | None = None


@dataclass
class ChangedMachine:
    machines: list[int]
    locations: list[tuple[Operation | None, Operation | None] | None]


@dataclass
class Tabu:
    machine: int
    location_arr: list[int]
    operation_arr: list[Operation]
    len: int

    @staticmethod
    def create_tabu(move_type: object, move: list[Operation], len_: int, data: Data) -> Tabu:
        from .tabu_search import Move

        v: Operation | None = None
        u: Operation | None = None
        if move_type == Move.vTou:
            v, u = move[0], move[1]
        elif move_type == Move.uTov:
            u, v = move[0], move[1]
        elif move_type == Move.innerTou:
            v, u = move[0], move[1]
        elif move_type == Move.innerTov:
            u, v = move[0], move[1]
        else:
            raise ValueError(f"Unknown move type: {move_type}")

        assert u is not None and v is not None
        machine = data.process_machine[u.job][u.operation_num][u.machine_index]
        return Tabu(machine, [u.machine_location, v.machine_location], [u, v], len_)
