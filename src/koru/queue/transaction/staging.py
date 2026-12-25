"""Proving a patch in an isolated worktree before it touches the workspace.

Nothing reaches the real tree until the patch has both applied and passed its
gate in isolation, so a bad patch — or one racing another agent's edits — costs
retained staging evidence rather than a broken workspace.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from koru.queue.patch_mode import (
    PATCH_DOES_NOT_APPLY,
    PROMOTION_BRANCH,
    PROMOTION_FAILED,
    VERIFY_BASELINE_FAILED,
    VERIFY_FAILED_ISOLATED,
    PatchOutcome,
    apply_unified_diff,
    staging_worktree,
)
from koru.queue.transaction.promotion import commit_on_run_branch
from koru.queue.transaction.result import PatchPlan, StagingResult
from koru.queue.transaction.verification import (
    BASELINE_OUTPUT_LIMIT,
    skip_verify_baseline,
    verify_output,
)
from koru.queue.types import CommandResult
from koru.queue.verification_sandbox import run_verification
from koru.queue.workspace import StagingAdmissionRequired, reverse_unified_diff


def stage_patch(
    plan: PatchPlan,
    shell_runner: Callable[[str, Path], CommandResult],
) -> StagingResult:
    """Report admission failure without falling back to shared-tree execution."""
    try:
        return _stage_patch(plan, shell_runner)
    except StagingAdmissionRequired as exc:
        return StagingResult.refused(PatchOutcome(code=PROMOTION_FAILED, message=str(exc)))


def _stage_patch(
    plan: PatchPlan,
    shell_runner: Callable[[str, Path], CommandResult],
) -> StagingResult:
    """Apply and verify the patch in isolation, if isolation is available at all.

    Under ``promotion_mode=branch`` the verified result is committed here and
    the branch ref outlives the worktree, so the shared tree is never written to.
    """
    with staging_worktree(plan.project, plan.targets) as staged:
        if staged is None:
            # Read-only checkouts cannot host a worktree. Say so rather than
            # returning something the caller could read as "verified" — deciding
            # what to do without isolation is not this phase's call to make.
            return StagingResult.unavailable()

        baseline = _record_baseline(plan, staged, shell_runner)

        applied = apply_unified_diff(staged, plan.diff)
        if not applied.ok:
            return StagingResult.refused(
                PatchOutcome(
                    code=PATCH_DOES_NOT_APPLY,
                    message=applied.detail,
                    retryable=True,
                    diagnostics=applied.detail,
                ),
            )

        verify = run_verification(plan.verify_command, staged, shell_runner)
        if verify.returncode != 0:
            if not baseline.ok:
                reverse_unified_diff(staged, plan.diff)
            return StagingResult.refused(_staged_verify_failure(plan, baseline, verify))

        if plan.mode == PROMOTION_BRANCH:
            promoted = commit_on_run_branch(plan, staged, applied.changed_files)
            if promoted is not None:
                return StagingResult.refused(promoted)
        else:
            reverse_unified_diff(staged, plan.diff)
        return StagingResult.verified(discriminating=baseline.discriminating)


@dataclass(frozen=True)
class _Baseline:
    """Whether the gate passed *before* the patch existed, and what it said."""

    ok: bool = True
    output: str = ""
    ran: bool = True

    @property
    def discriminating(self) -> bool | None:
        """Whether a pass after the patch differs from the result before it."""
        return not self.ok if self.ran else None


def _record_baseline(
    plan: PatchPlan,
    staged: Path,
    shell_runner: Callable[[str, Path], CommandResult],
) -> _Baseline:
    """Run the gate on the unpatched worktree, but do not decide on it yet.

    A red baseline means two very different things: a suite that cannot run here
    at all (fixtures resolved outside the repo), or code that is broken precisely
    because this ticket is the repair. Only the post-patch result tells them
    apart — red→green is a fix.
    """
    if skip_verify_baseline(plan.ticket):
        return _Baseline(ran=False)
    result = run_verification(plan.verify_command, staged, shell_runner)
    if result.returncode == 0:
        return _Baseline()
    return _Baseline(ok=False, output=verify_output(result, limit=BASELINE_OUTPUT_LIMIT))


def _staged_verify_failure(
    plan: PatchPlan,
    baseline: _Baseline,
    verify: CommandResult,
) -> PatchOutcome:
    """Explain a gate that failed in isolation, in the light of the baseline."""
    output = verify_output(verify)
    if baseline.ok:
        return PatchOutcome(
            code=VERIFY_FAILED_ISOLATED,
            message=(
                "patch failed verification in an isolated worktree, so the workspace "
                f"was left untouched. `{plan.verify_command}` exited "
                f"{verify.returncode}: {output}"
            ),
        )
    # Red before, red after: the patch is not what made it fail, so the agent
    # cannot be judged on this and re-asking will not help.
    return PatchOutcome(
        code=VERIFY_BASELINE_FAILED,
        message=(
            f"`{plan.verify_command}` already failed in a clean worktree before the "
            "patch and still fails after it, so the patch could not be judged "
            "there and nothing was promoted. Either the suite depends on paths "
            "outside the repository — re-run with KORU_QUEUE_WORKTREE=0 to verify "
            "in the checkout itself — or the patch does not fix the reported "
            f"defect. Before: {baseline.output} After: {output}"
        ),
    )
