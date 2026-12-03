"""Base solver contract and solver registry."""

from __future__ import annotations

from abc import ABC, abstractmethod

from evals.schemas.task import SolverContext, SolverResult


class BaseSolver(ABC):
    """Abstract interface for evaluation solvers."""

    name: str

    @abstractmethod
    def solve(self, context: SolverContext) -> SolverResult:
        """Propose file edits for the given task context without seeing hidden tests."""


def get_solver(name: str) -> BaseSolver:
    """Resolve a registered solver by name."""
    from evals.solvers.null_solver import NullSolver

    registry: dict[str, type[BaseSolver]] = {
        "null": NullSolver,
    }
    key = name.strip().lower()
    if key not in registry:
        available = ", ".join(sorted(registry))
        raise ValueError(f"Unknown solver '{name}'. Available solvers: {available}")
    return registry[key]()
