import unittest
import numpy as np
from vrp_solver import VRPSolver
from verify_solution import verify


class RegressionTests(unittest.TestCase):
    def setUp(self):
        self.solver = VRPSolver.__new__(VRPSolver)
        self.solver.depot_id = 0
        self.solver.distance_matrix = np.array([[0, 5.123], [5.123, 0]])

    def test_fixed_cost_boundaries(self):
        for n, cost in [(0, 0), (10, 0), (11, 100), (12, 250), (13, 450), (14, 700)]:
            with self.subTest(vehicles=n):
                self.assertEqual(self.solver.calc_fixed_cost(n), cost)

    def test_single_customer_round_trip(self):
        self.assertAlmostEqual(self.solver.calc_route_distance([1]), 10.246)
        self.assertEqual(self.solver.calc_route_distance([]), 0)

    def test_independent_verifier_singleton_and_truncation(self):
        r = verify({1: (31.5, 16.5, 100)}, [[1]])
        self.assertEqual(r['distance'], 2.828)
        self.assertEqual(r['objective'], 2.828)

    def test_missing_customer_rejected(self):
        with self.assertRaises(ValueError):
            verify({1: (0, 0, 1), 2: (1, 1, 1)}, [[1]])

    def test_duplicate_or_invalid_customer_rejected(self):
        for routes in [[[1, 1]], [[1, 197]]]:
            with self.subTest(routes=routes), self.assertRaises(ValueError):
                verify({1: (0, 0, 1)}, routes)

    def test_capacity_violation_rejected(self):
        with self.assertRaises(ValueError):
            verify({1: (0, 0, 200), 2: (1, 1, 200)}, [[1, 2]])


if __name__ == '__main__':
    unittest.main(verbosity=2)
