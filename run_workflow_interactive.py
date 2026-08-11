#!/usr/bin/env python
"""Interactive workflow runner with approval gates."""

import sys
import os

# Set up path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from agentic_sdlc.dispatcher import execute_workflow
from pathlib import Path

def main():
    print("\n" + "=" * 80)
    print("AGENTIC SDLC WORKFLOW — Interactive Execution with Approval Gates")
    print("=" * 80)
    print()

    requirement = "As a customer, I want to reset my password, so that I can regain access to my account."
    print(f"Requirement: {requirement}")
    print()
    print("The workflow will pause at each approval gate and wait for your explicit approval.")
    print("You must type 'yes' or 'no' at each checkpoint before proceeding.")
    print()

    result = execute_workflow(
        requirement=requirement,
        command="Execute Agentic SDLC Workflow",
        repo_root=Path(__file__).parent,
        require_approval=True,
    )

    print()
    print("=" * 80)
    print("WORKFLOW COMPLETED")
    print("=" * 80)
    print(f"Run ID: {result.run_id}")
    print(f"Status: {result.status}")
    print(f"Run Log: {result.run_log_path}")
    print()

    # Show phase summary
    print(f"Phases executed: {len(result.phase_records)}")
    for record in result.phase_records:
        print(f"  Phase {record.number}: {record.name:25s} - {record.status}")

    return 0 if result.status == "completed" else 1

if __name__ == "__main__":
    sys.exit(main())
