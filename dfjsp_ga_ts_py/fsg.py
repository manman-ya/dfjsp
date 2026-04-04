from __future__ import annotations

from .data import Data
from .utils import RNG, shuffle


class FSG:
    def __init__(
        self,
        data: Data | None = None,
        factory_arr: list[int] | None = None,
        job_arr: list[int] | None = None,
        machine_index_arr: list[list[int]] | None = None,
        fitness_arr: list[float] | None = None,
        rng=None,
    ) -> None:
        self.factory_arr = factory_arr
        self.job_arr = job_arr
        self.machine_index_arr = machine_index_arr
        self.fitness_arr = fitness_arr
        if data is not None:
            self._init_from_data(data, rng or RNG)

    def _init_from_data(self, data: Data, rng) -> None:
        self.factory_arr = [rng.randrange(data.factory_count) for _ in range(data.job_count)]

        self.job_arr = []
        for job in range(data.job_count):
            self.job_arr.extend([job] * data.operation_count[job])
        shuffle(self.job_arr)

        self.machine_index_arr = []
        for job in range(data.job_count):
            row = []
            for op in range(data.operation_count[job]):
                row.append(rng.randrange(len(data.process_machine[job][op])))
            self.machine_index_arr.append(row)

    def clone(self) -> FSG:
        return FSG(
            None,
            self.factory_arr.copy() if self.factory_arr is not None else None,
            self.job_arr.copy() if self.job_arr is not None else None,
            [row.copy() for row in self.machine_index_arr] if self.machine_index_arr is not None else None,
            None if self.fitness_arr is None else self.fitness_arr.copy(),
        )

