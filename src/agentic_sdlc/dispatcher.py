"""Executable dispatcher for the Agentic SDLC workflow."""

from __future__ import annotations

import argparse
import secrets
from datetime import datetime, timezone
from pathlib import Path

from agentic_sdlc import artifacts
from agentic_sdlc.agentspec import assert_agent_chain_exists, load_agent_spec
from agentic_sdlc.mcp_support import check_confluence_readiness, load_mcp_availability, require_core_mcp
from agentic_sdlc.models import PhaseRecord, WorkflowResult
from agentic_sdlc.phases import execute_phase, get_phase_definitions
from agentic_sdlc.runlog import write_run_log

EXECUTE_COMMAND = "Execute Agentic SDLC Workflow"
EXPECTED_AGENT_CHAIN = (
    "requirements-analyst",
    "architect",
    "design-reviewer",
    "implementation-planner",
    "developer",
    "code-reviewer",
    "test-engineer",
    "reporting-agent",
    "release-manager",
)

# Phases requiring explicit human approval before proceeding to next phase
APPROVAL_GATES = {
    "architect": "Architecture Review output requires human approval before proceeding to Design Review.",
    "design-reviewer": "Design Review Approved verdict requires human confirmation before proceeding to Implementation Planning.",
    "implementation-planner": "Implementation Plan requires human approval before development begins.",
    "code-reviewer": "Implementation Review Approved verdict requires human confirmation before proceeding to Verification.",
    "test-engineer": "Verification results require human confirmation before proceeding to Reporting.",
    "release-manager": "Release / PR generation requires explicit human confirmation before a pull request is created.",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agentic-sdlc", description=__doc__)
    parser.add_argument("--command", required=True, help="Workflow command trigger phrase.")
    parser.add_argument("--requirement", required=True, help="Raw requirement/user story text.")
    parser.add_argument("--repo-root", help="Override repository root path.")
    parser.add_argument("--require-approval", action="store_true", default=False, help="Require explicit human approval at each gate before proceeding.")
    return parser


def _repo_root_from_module() -> Path:
    return Path(__file__).resolve().parents[2]


def _request_approval(agent_name: str) -> bool:
    """Request explicit human approval for a gated phase. Returns True if approved, False if denied."""
    if agent_name not in APPROVAL_GATES:
        return True  # Not a gated phase

    reason = APPROVAL_GATES[agent_name]
    print()
    print("=" * 80)
    print("[APPROVAL GATE] — Workflow Paused")
    print("=" * 80)
    print(f"Agent: {agent_name}")
    print(f"Reason: {reason}")
    print()
    response = input("Do you approve proceeding? (yes/no): ").strip().lower()

    if response in ("yes", "y", "approve"):
        print(">> Approval granted. Proceeding to next phase...")
        print("=" * 80)
        print()
        return True
    else:
        print(">> Approval denied. Workflow halted.")
        print("=" * 80)
        print()
        return False


def _make_run_id(now: datetime | None = None) -> str:
    utc_now = now or datetime.now(timezone.utc)
    stamp = utc_now.strftime("%Y%m%dT%H%M%S")
    suffix = secrets.token_hex(2)
    return f"WF-{stamp}-{suffix}"


def _validate_orchestrator(repo_root: Path) -> None:
    orchestrator_path = repo_root / ".claude" / "agents" / "orchestrator.md"
    spec = load_agent_spec(orchestrator_path)
    if spec.agents != EXPECTED_AGENT_CHAIN:
        expected = ", ".join(EXPECTED_AGENT_CHAIN)
        actual = ", ".join(spec.agents)
        raise RuntimeError(f"Orchestrator agent chain mismatch. Expected [{expected}], got [{actual}]")
    assert_agent_chain_exists(repo_root, spec.agents)


def _ensure_previous_phase_produced_output(previous_record: PhaseRecord) -> None:
    """Gate phase advancement on the prior phase having produced its declared output.

    Outputs are dynamic, in-memory content (no artifact files on disk), so
    gating checks the PhaseRecord itself rather than filesystem existence.
    """
    if not previous_record.artifacts:
        raise RuntimeError(
            f"Missing prior phase output: phase {previous_record.number} "
            f"({previous_record.name}) produced no content."
        )


def execute_workflow(
    requirement: str,
    command: str,
    repo_root: Path | None = None,
    require_approval: bool = False,
) -> WorkflowResult:
    """Execute all SDLC phases with gating and run-log generation.

    Args:
        requirement: The user story or requirement text.
        command: The workflow command trigger phrase.
        repo_root: Override repository root path.
        require_approval: If True, pause at each approval gate for explicit human confirmation.
    """

    if command != EXECUTE_COMMAND:
        raise ValueError(f"Unsupported command '{command}'. Expected '{EXECUTE_COMMAND}'.")

    root = repo_root or _repo_root_from_module()
    _validate_orchestrator(root)

    run_id = _make_run_id()
    feature_name = artifacts.derive_feature_name(requirement)
    mcp_availability = load_mcp_availability(root)
    confluence_ready, confluence_reason = check_confluence_readiness(root)
    phase_defs = get_phase_definitions(root)

    phase_records: list[PhaseRecord] = []
    workflow_status = "completed"

    def _persist(status: str) -> Path:
        """Persist all phase output produced so far to workflow-runs/ immediately.

        Called after every phase (success, denial, or failure) so downstream
        agents always have a disk-backed source of truth instead of relying on
        the orchestrating process's in-memory phase_records.
        """
        return write_run_log(
            repo_root=root,
            run_id=run_id,
            command=command,
            requirement=requirement,
            phase_records=phase_records,
            workflow_status=status,
        )

    for phase in phase_defs:
        record = PhaseRecord(
            number=phase.number,
            name=phase.name,
            agent=phase.agent,
            required_mcp=list(phase.required_mcp),
            mcp_available={name: mcp_availability.get(name, False) for name in phase.required_mcp},
        )

        try:
            if phase_records:
                _ensure_previous_phase_produced_output(phase_records[-1])

            require_core_mcp(mcp_availability, phase.required_mcp)

            execute_phase(
                phase=phase,
                record=record,
                run_id=run_id,
                repo_root=root,
                feature_name=feature_name,
                requirement=requirement,
                phase_records=phase_records,
                confluence_available=confluence_ready,
                confluence_reason=confluence_reason,
            )

            # After successful phase execution, check if approval is required for the next phase
            if require_approval and phase.number < len(phase_defs):
                next_phase = phase_defs[phase.number]
                if next_phase.agent in APPROVAL_GATES:
                    if not _request_approval(next_phase.agent):
                        record.completed_at = datetime.now(timezone.utc)
                        phase_records.append(record)
                        workflow_status = "blocked"
                        _persist(workflow_status)
                        break

        except Exception as exc:  # noqa: BLE001 - phase-level resilience required
            record.started_at = record.started_at or datetime.now(timezone.utc)
            record.completed_at = datetime.now(timezone.utc)
            record.status = "failed"
            record.error = str(exc)
            phase_records.append(record)
            workflow_status = "blocked"
            _persist(workflow_status)
            break

        phase_records.append(record)
        is_last_phase = phase.number == len(phase_defs)
        _persist(workflow_status if is_last_phase else "in_progress")

    run_log_path = _persist(workflow_status)

    return WorkflowResult(
        run_id=run_id,
        status=workflow_status,
        run_log_path=run_log_path,
        phase_records=phase_records,
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    root = Path(args.repo_root).resolve() if args.repo_root else None
    result = execute_workflow(
        requirement=args.requirement,
        command=args.command,
        repo_root=root,
        require_approval=args.require_approval,
    )

    print(f"Workflow Run ID: {result.run_id}")
    print(f"Workflow Status: {result.status}")
    print(f"Run Log: {result.run_log_path}")

    if result.status == "completed":
        return 0
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
