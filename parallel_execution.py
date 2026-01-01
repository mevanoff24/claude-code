"""Parallel execution for independent steps."""

from typing import List, Set, Dict
from dataclasses import dataclass
from core_types import PlanStep, ToolName
import asyncio


@dataclass
class DependencyGraph:
    """Dependency graph for parallel execution."""
    steps: List[PlanStep]
    dependencies: Dict[int, Set[int]]  # step_id -> set of dependency step_ids

    def __init__(self, steps: List[PlanStep]):
        """Initialize dependency graph.

        Args:
            steps: List of plan steps
        """
        self.steps = steps
        self.dependencies = self._analyze_dependencies()

    def _analyze_dependencies(self) -> Dict[int, Set[int]]:
        """Analyze dependencies between steps.

        Returns:
            Dictionary mapping step_id to set of dependency step_ids
        """
        dependencies = {step.id: set() for step in self.steps}

        # Track what files/resources each step touches
        step_reads = {}
        step_writes = {}

        for step in self.steps:
            step_reads[step.id] = set()
            step_writes[step.id] = set()

            # Analyze step for file operations
            if step.tool == ToolName.READ_FILE:
                path = step.arguments.get('path', '')
                step_reads[step.id].add(path)

            elif step.tool == ToolName.WRITE_FILE:
                path = step.arguments.get('path', '')
                step_writes[step.id].add(path)

            elif step.tool == ToolName.BASH:
                command = step.arguments.get('command', '')
                # Parse command for file operations
                if '>' in command or '>>' in command:
                    # Writing to file
                    parts = command.split('>')
                    if len(parts) > 1:
                        filename = parts[-1].strip().split()[0]
                        step_writes[step.id].add(filename)

                # Check if reading files
                for potential_file in command.split():
                    if '.' in potential_file and '/' not in potential_file:
                        step_reads[step.id].add(potential_file)

        # Build dependencies: if step B reads what step A writes, B depends on A
        for i, step_b in enumerate(self.steps):
            for j, step_a in enumerate(self.steps[:i]):  # Only look at previous steps
                # Read-after-write dependency
                if step_writes[step_a.id] & step_reads[step_b.id]:
                    dependencies[step_b.id].add(step_a.id)

                # Write-after-write dependency (sequential writes to same file)
                if step_writes[step_a.id] & step_writes[step_b.id]:
                    dependencies[step_b.id].add(step_a.id)

                # Write-after-read dependency
                if step_reads[step_a.id] & step_writes[step_b.id]:
                    dependencies[step_b.id].add(step_a.id)

        return dependencies

    def get_execution_batches(self) -> List[List[PlanStep]]:
        """Get batches of steps that can execute in parallel.

        Returns:
            List of batches, where each batch can run in parallel
        """
        batches = []
        completed = set()
        remaining = set(step.id for step in self.steps)

        while remaining:
            # Find steps with all dependencies completed
            ready = []
            for step_id in remaining:
                deps = self.dependencies[step_id]
                if deps.issubset(completed):
                    ready.append(step_id)

            if not ready:
                # Circular dependency or error - execute remaining sequentially
                ready = list(remaining)

            # Get step objects for this batch
            batch = [step for step in self.steps if step.id in ready]
            batches.append(batch)

            # Mark as completed
            completed.update(ready)
            remaining -= set(ready)

        return batches

    def can_parallelize(self) -> bool:
        """Check if any parallelization is possible.

        Returns:
            True if at least one batch has multiple steps
        """
        batches = self.get_execution_batches()
        return any(len(batch) > 1 for batch in batches)

    def get_parallelization_summary(self) -> str:
        """Get summary of parallelization opportunities.

        Returns:
            Formatted summary string
        """
        batches = self.get_execution_batches()
        total_steps = len(self.steps)
        parallel_steps = sum(len(batch) - 1 for batch in batches if len(batch) > 1)

        summary = f"Parallelization Analysis:\n"
        summary += f"  Total steps: {total_steps}\n"
        summary += f"  Execution batches: {len(batches)}\n"
        summary += f"  Parallelizable steps: {parallel_steps}\n\n"

        for i, batch in enumerate(batches, 1):
            if len(batch) > 1:
                summary += f"  Batch {i} (PARALLEL - {len(batch)} steps):\n"
            else:
                summary += f"  Batch {i} (sequential):\n"
            for step in batch:
                summary += f"    - Step {step.id}: {step.description}\n"

        return summary


class ParallelExecutor:
    """Execute plan steps with parallelization where possible."""

    def __init__(self, executor):
        """Initialize parallel executor.

        Args:
            executor: Base execution agent
        """
        self.executor = executor

    async def execute_batch(self, batch: List[PlanStep]) -> List:
        """Execute a batch of steps in parallel.

        Args:
            batch: List of steps to execute

        Returns:
            List of results
        """
        if len(batch) == 1:
            # Single step - execute normally
            return [self.executor.execute_step(batch[0])]

        # Multiple steps - execute in parallel
        print(f"  ⚡ Executing {len(batch)} steps in parallel...")

        # Run all steps concurrently
        tasks = [
            asyncio.to_thread(self.executor.execute_step, step)
            for step in batch
        ]

        results = await asyncio.gather(*tasks)
        return results

    async def execute_plan_parallel(self, plan: List[PlanStep],
                                    on_step_start=None,
                                    on_step_complete=None) -> bool:
        """Execute plan with parallelization.

        Args:
            plan: List of plan steps
            on_step_start: Callback for step start (step)
            on_step_complete: Callback for step complete (step, result)

        Returns:
            True if all steps completed successfully
        """
        # Analyze dependencies
        graph = DependencyGraph(plan)
        batches = graph.get_execution_batches()

        # Print parallelization info
        if graph.can_parallelize():
            print("\n" + graph.get_parallelization_summary())

        # Execute batches
        for batch in batches:
            # Notify start for each step in batch
            if on_step_start:
                for step in batch:
                    on_step_start(step)

            # Execute batch (parallel or sequential)
            results = await self.execute_batch(batch)

            # Process results
            for step, result in zip(batch, results):
                step.result = result
                step.completed = True

                if on_step_complete:
                    on_step_complete(step, result)

        # Check overall success
        return all(step.result.success for step in plan if step.result)


def can_parallelize_steps(steps: List[PlanStep]) -> bool:
    """Quick check if steps can be parallelized.

    Args:
        steps: List of plan steps

    Returns:
        True if parallelization is possible
    """
    if len(steps) < 2:
        return False

    graph = DependencyGraph(steps)
    return graph.can_parallelize()