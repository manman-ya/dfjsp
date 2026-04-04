from __future__ import annotations

from .chrom import Chrom
from .fsg import FSG


def initialize_pop(pop_size: int, data) -> list[FSG]:
    pop: list[FSG] = []
    for _ in range(pop_size):
        fsg = FSG(data)
        fitness_fsg = [0.0 for _ in range(data.factory_count)]

        factory_arr = fsg.factory_arr
        job_arr = fsg.job_arr
        machine_arr = fsg.machine_index_arr

        job_list_of_factory: list[list[int]] = [[] for _ in range(data.factory_count)]
        for job in job_arr:
            factory = factory_arr[job]
            job_list_of_factory[factory].append(job)

        for j in range(data.factory_count):
            code = list(job_list_of_factory[j])
            chrom = Chrom(code, machine_arr, data)
            fitness_fsg[j] = chrom.fitness

        fsg.fitness_arr = fitness_fsg
        pop.append(fsg)

    return pop


def get_best(pop: list[FSG]) -> FSG:
    best = pop[0]
    best_value = max(best.fitness_arr)
    for candidate in pop[1:]:
        candidate_value = max(candidate.fitness_arr)
        if candidate_value < best_value:
            best = candidate
            best_value = candidate_value
    return best

