"""Test approval gates with simulated approvals."""

import sys
import os
from io import StringIO
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from agentic_sdlc.dispatcher import execute_workflow

def test_workflow_with_all_approvals():
    """Execute workflow with all approvals granted."""

    # Simulate user approving all gates by returning "yes" for each input() call
    approval_responses = ["yes"] * 10  # 6 gates, with buffer
    response_index = [0]  # Use list to allow modification in nested function

    def mock_input(prompt):
        nonlocal response_index
        result = approval_responses[response_index[0]] if response_index[0] < len(approval_responses) else "no"
        response_index[0] += 1
        print(f"{prompt}{result}")  # Echo the response so user can see it
        return result

    print("=" * 80)
    print("FULL WORKFLOW EXECUTION — All Approval Gates Approved")
    print("=" * 80)
    print()

    with patch('builtins.input', side_effect=mock_input):
        result = execute_workflow(
            requirement="As a customer, I want to reset my password, so that I can regain access to my account.",
            command="Execute Agentic SDLC Workflow",
            repo_root=Path(__file__).parent,
            require_approval=True,
        )

    print()
    print("=" * 80)
    print("FINAL WORKFLOW RESULT")
    print("=" * 80)
    print(f"Run ID: {result.run_id}")
    print(f"Status: {result.status}")
    print(f"Total Phases: {len(result.phase_records)}")
    print()

    for record in result.phase_records:
        status_icon = "✓" if record.status == "success" else "✗"
        print(f"{status_icon} Phase {record.number}: {record.name:25s} - {record.status:10s} - Agent: {record.agent}")

    print()
    print("=" * 80)
    print(f"Workflow Completion: {result.status.upper()}")
    print("=" * 80)
    print(f"Run Log: {result.run_log_path}")
    print()

if __name__ == "__main__":
    test_workflow_with_all_approvals()
