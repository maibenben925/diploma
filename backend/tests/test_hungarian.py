import pytest
import numpy as np
from scipy.optimize import linear_sum_assignment


class TestHungarianAlgorithm:
    def test_simple_3x3(self):
        cost_matrix = np.array([
            [1, 2, 3],
            [2, 1, 3],
            [3, 2, 1],
        ], dtype=float)
        row_ind, col_ind = linear_sum_assignment(cost_matrix)
        assert list(row_ind) == [0, 1, 2]
        total = cost_matrix[row_ind, col_ind].sum()
        assert total == 3

    def test_no_assignment_case(self):
        cost_matrix = np.array([
            [1e9, 1e9],
            [5, 1e9],
        ], dtype=float)
        k = max(cost_matrix.shape)
        padded = np.full((k, k), 1e9, dtype=float)
        padded[:2, :2] = cost_matrix
        row_ind, col_ind = linear_sum_assignment(padded)
        assert len(row_ind) == 2

    def test_more_lessons_than_classrooms(self):
        cost_matrix = np.array([
            [1, 5],
            [3, 2],
            [4, 6],
        ], dtype=float)
        n, m = cost_matrix.shape
        k = max(n, m)
        padded = np.full((k, k), 1e6, dtype=float)
        padded[:n, :m] = cost_matrix
        row_ind, col_ind = linear_sum_assignment(padded)
        assigned_count = sum(1 for r, c in zip(row_ind, col_ind) if r < n and c < m)
        assert assigned_count <= m

    def test_rectangular_wide(self):
        cost_matrix = np.array([
            [1, 3, 5],
        ], dtype=float)
        n, m = cost_matrix.shape
        k = max(n, m)
        padded = np.full((k, k), 0, dtype=float)
        padded[:n, :m] = cost_matrix
        row_ind, col_ind = linear_sum_assignment(padded)
        assert row_ind[0] == 0
        assert col_ind[0] == 0
