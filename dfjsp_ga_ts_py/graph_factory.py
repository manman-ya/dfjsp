from __future__ import annotations

from .data import Data
from .models import Operation


def create_operation_arr(data: Data) -> list[list[Operation]]:
    job_count = data.job_count
    operation_count = data.operation_count

    all_operation: list[list[Operation]] = []
    for i in range(job_count):
        all_operation.append([Operation(i, j) for j in range(operation_count[i])])

    for i in range(job_count):
        for j in range(operation_count[i]):
            if j == 0:
                all_operation[i][j].jp = None
                all_operation[i][j].js = all_operation[i][j + 1] if operation_count[i] > 1 else None
            elif j == operation_count[i] - 1:
                all_operation[i][j].jp = all_operation[i][j - 1]
                all_operation[i][j].js = None
            else:
                all_operation[i][j].jp = all_operation[i][j - 1]
                all_operation[i][j].js = all_operation[i][j + 1]

    return all_operation

