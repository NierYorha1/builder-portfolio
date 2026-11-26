"""Run corrected coursework solver, independently verify, and save evidence."""
import contextlib
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path
from vrp_solver import VRPSolver
from verify_solution import read_customers, verify


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for stream in self.streams:
            stream.write(text)
            stream.flush()

    def flush(self):
        for stream in self.streams:
            stream.flush()


def main():
    root = Path(__file__).resolve().parent
    filename = root / '期末大作业-数据.xlsx'
    with (root / 'run_log.txt').open('w', encoding='utf-8') as log:
        with contextlib.redirect_stdout(Tee(sys.stdout, log)):
            solver = VRPSolver(filename)
            started = time.perf_counter()
            routes, objective, fixed, distance = solver.solve()
            elapsed = time.perf_counter() - started
            customers = read_customers(filename)
            baseline = verify(customers, solver.initial_solution)
            final = verify(customers, routes)
            for reported, checked in [(solver.initial_cost, baseline['objective']),
                                      (objective, final['objective']),
                                      (fixed, final['fixed_cost']), (distance, final['distance'])]:
                if not math.isclose(float(reported), checked, rel_tol=0, abs_tol=1e-7):
                    raise ValueError(f'Independent cost mismatch: {reported} vs {checked}')
            result = {'environment': {'python': sys.version, 'platform': platform.platform(),
                                     'processor': platform.processor()},
                      'data_sha256': hashlib.sha256(filename.read_bytes()).hexdigest(),
                      'solver_sha256': hashlib.sha256((root / 'vrp_solver.py').read_bytes()).hexdigest(),
                      'parameters': {'tabu_tenure': solver.tabu_tenure,
                                     'max_iterations': solver.max_iterations,
                                     'max_no_improvement': solver.max_no_improvement},
                      'solve_wall_seconds': elapsed,
                      'iterations_run': solver.iterations_run,
                      'best_found_iteration': solver.best_found_iteration,
                      'stop_reason': solver.stop_reason,
                      'baseline': baseline, 'final': final,
                      'improvement_percent': 100 * (baseline['objective'] - final['objective']) / baseline['objective'],
                      'improvement_trace': solver.improvement_trace,
                      'limitations': ['Single supplied instance, single run',
                                      'Best-found solution, not a proven global optimum',
                                      'Wall time applies only to this machine and implementation']}
            (root / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            solver.print_solution(routes, objective, fixed, distance)
            print(f"Independent validation: PASS; improvement={result['improvement_percent']:.4f}%")
            print(f'Iterations={solver.iterations_run}; best found at={solver.best_found_iteration}')
            print(f'Solve wall time={elapsed:.3f} seconds; stop={solver.stop_reason}')


if __name__ == '__main__':
    main()
