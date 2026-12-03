"""Trivial baseline solver that makes no code edits."""

from evals.schemas.task import SolverContext, SolverResult
from evals.solvers.base import BaseSolver


class NullSolver(BaseSolver):
    """Baseline solver that leaves starter files untouched to verify the eval pipeline."""

    name = "null"

    def solve(self, context: SolverContext) -> SolverResult:
        """Return empty edits and null telemetry without modifying the workspace."""
        _ = context
        return SolverResult(
            file_edits={},
            model_name=None,
            input_tokens=None,
            output_tokens=None,
            retry_count=None,
        )
