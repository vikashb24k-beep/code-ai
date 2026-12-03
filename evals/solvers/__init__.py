"""Evaluation solver implementations."""

from evals.solvers.base import BaseSolver, get_solver
from evals.solvers.null_solver import NullSolver

__all__ = ["BaseSolver", "NullSolver", "get_solver"]
