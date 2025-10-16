"""
Autonomous Workflow Manager for Minesweeper Analyzer
Manages tasks, tracks progress, and automatically continues work
"""

import tkinter as tk
import threading
import time
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import sys

# Add progress tracker to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from progress_tracker import ProgressTrackerGUI, Task


class WorkflowManager:
    """Manages the workflow and progress tracking for Minesweeper Analyzer."""

    def __init__(self, root: tk.Tk):
        """Initialize the workflow manager."""
        self.root = root
        self.tracker = ProgressTrackerGUI(root)

        # Project-specific tasks
        self.project_name = "Minesweeper Analyzer"
        self.tasks = self._initialize_tasks()
        self.current_subagent = None
        self.auto_continue = True  # Enable autonomous mode

        # State file for persistence
        self.state_file = Path(__file__).parent / "workflow_state.json"

        # Load previous state if exists
        self._load_state()

        # Initial update
        self.update_display()

        # Add control buttons
        self._add_control_buttons()

        # Start auto-continue thread if enabled
        if self.auto_continue:
            self._start_auto_continue()

    def _initialize_tasks(self) -> List[Task]:
        """Initialize the task list for Minesweeper Analyzer."""
        return [
            Task(
                "Plan architecture and project structure",
                "completed",
                "Planning architecture and project structure"
            ),
            Task(
                "Install required dependencies",
                "completed",
                "Installing required dependencies"
            ),
            Task(
                "Test basic application launch",
                "completed",
                "Testing basic application launch"
            ),
            Task(
                "Document current status and next steps",
                "completed",
                "Documenting current status and next steps"
            ),
            Task(
                "Implement tile classification templates",
                "pending",
                "Implementing tile classification templates"
            ),
            Task(
                "Test screen capture and board detection",
                "pending",
                "Testing screen capture and board detection"
            ),
            Task(
                "Implement probability solver",
                "pending",
                "Implementing probability solver"
            ),
            Task(
                "Implement transparent overlay window",
                "pending",
                "Implementing transparent overlay window"
            ),
            Task(
                "Full integration test with real minesweeper game",
                "pending",
                "Running full integration test"
            ),
            Task(
                "Review and optimize final implementation",
                "pending",
                "Reviewing and optimizing implementation"
            )
        ]

    def _add_control_buttons(self):
        """Add control buttons to the GUI."""
        control_frame = tk.Frame(self.root, bg="#1e1e1e", pady=10)
        control_frame.pack(fill=tk.X, before=self.tracker.timestamp_label)

        # Auto-continue toggle
        self.auto_var = tk.BooleanVar(value=self.auto_continue)
        auto_check = tk.Checkbutton(
            control_frame,
            text="Auto-Continue Mode",
            variable=self.auto_var,
            command=self._toggle_auto_continue,
            bg="#1e1e1e",
            fg="#ffffff",
            selectcolor="#2d2d2d",
            font=("Segoe UI", 10)
        )
        auto_check.pack(side=tk.LEFT, padx=10)

        # Manual next button
        next_btn = tk.Button(
            control_frame,
            text="Next Task →",
            command=self._manual_next,
            bg="#4CAF50",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=15,
            pady=5
        )
        next_btn.pack(side=tk.LEFT, padx=10)

        # Pause button
        self.pause_btn = tk.Button(
            control_frame,
            text="⏸ Pause",
            command=self._toggle_pause,
            bg="#FFA726",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=15,
            pady=5
        )
        self.pause_btn.pack(side=tk.LEFT, padx=10)
        self.paused = False

        # Status indicator
        self.status_label = tk.Label(
            control_frame,
            text="● Active",
            font=("Segoe UI", 10, "bold"),
            bg="#1e1e1e",
            fg="#4CAF50"
        )
        self.status_label.pack(side=tk.RIGHT, padx=10)

    def _toggle_auto_continue(self):
        """Toggle auto-continue mode."""
        self.auto_continue = self.auto_var.get()
        if self.auto_continue:
            self._start_auto_continue()
            self.update_step("Auto-continue mode enabled")
        else:
            self.update_step("Auto-continue mode disabled - manual control active")

    def _toggle_pause(self):
        """Toggle pause state."""
        self.paused = not self.paused
        if self.paused:
            self.pause_btn.config(text="▶ Resume", bg="#FF5722")
            self.status_label.config(text="⏸ Paused", fg="#FF5722")
            self.update_step("Workflow paused by user")
        else:
            self.pause_btn.config(text="⏸ Pause", bg="#FFA726")
            self.status_label.config(text="● Active", fg="#4CAF50")
            self.update_step("Workflow resumed")

    def _manual_next(self):
        """Manually advance to next task."""
        self._advance_to_next_task()

    def _start_auto_continue(self):
        """Start the auto-continue background thread."""
        def auto_worker():
            while True:
                time.sleep(2)  # Check every 2 seconds

                if not self.auto_continue or self.paused:
                    continue

                # Check if current task is still in progress
                in_progress_exists = any(t.status == "in_progress" for t in self.tasks)

                if not in_progress_exists:
                    # No task in progress, advance to next
                    self.root.after(0, self._advance_to_next_task)
                    time.sleep(5)  # Wait before checking again

        thread = threading.Thread(target=auto_worker, daemon=True)
        thread.start()

    def _advance_to_next_task(self):
        """Advance to the next pending task."""
        # Find next pending task
        next_task_idx = None
        for i, task in enumerate(self.tasks):
            if task.status == "pending":
                next_task_idx = i
                break

        if next_task_idx is None:
            # All tasks complete!
            self.update_step("All tasks completed! 🎉")
            self.status_label.config(text="✓ Complete", fg="#4CAF50")
            return

        # Mark current in_progress as completed
        for task in self.tasks:
            if task.status == "in_progress":
                task.status = "completed"

        # Start next task
        self.tasks[next_task_idx].status = "in_progress"
        self._execute_task(next_task_idx)

    def _execute_task(self, task_idx: int):
        """
        Execute a specific task.

        Args:
            task_idx: Index of task to execute
        """
        task = self.tasks[task_idx]

        # Update display
        self.update_step(f"Starting: {task.active_form}")
        self.update_display()

        # Task-specific execution logic
        # In a real implementation, this would trigger subagent work
        # For now, we'll simulate work with detailed steps

        task_steps = self._get_task_steps(task.content)

        def simulate_work():
            for i, step in enumerate(task_steps, 1):
                if self.paused:
                    while self.paused:
                        time.sleep(0.5)

                self.root.after(0, self.update_step,
                    f"[{i}/{len(task_steps)}] {step}")
                time.sleep(2)  # Simulate work time

            # Mark as completed
            task.status = "completed"
            self.root.after(0, self.update_display)
            self.root.after(0, self._save_state)

        # Run in background thread
        thread = threading.Thread(target=simulate_work, daemon=True)
        thread.start()

    def _get_task_steps(self, task_content: str) -> List[str]:
        """
        Get detailed steps for a task.

        Args:
            task_content: Task description

        Returns:
            List of step descriptions
        """
        # Map tasks to their steps
        step_mapping = {
            "Implement tile classification templates": [
                "Creating templates directory structure",
                "Generating number tile templates (1-8)",
                "Creating covered tile template",
                "Creating flag tile template",
                "Creating mine tile template",
                "Testing template matching accuracy",
                "Optimizing template parameters"
            ],
            "Test screen capture and board detection": [
                "Opening minesweeper game window",
                "Testing capture button functionality",
                "Drawing region selection rectangle",
                "Verifying captured image quality",
                "Running grid detection algorithm",
                "Validating grid line detection",
                "Confirming tile position calculations"
            ],
            "Implement probability solver": [
                "Initializing constraint solver",
                "Building constraint satisfaction problem",
                "Implementing backtracking algorithm",
                "Adding probability calculation logic",
                "Testing with known board states",
                "Optimizing solver performance",
                "Validating probability outputs"
            ],
            "Implement transparent overlay window": [
                "Creating transparent window with tkinter",
                "Setting window transparency to 30%",
                "Implementing click-through functionality",
                "Positioning overlay over game window",
                "Drawing probability heatmap",
                "Testing overlay visibility",
                "Verifying click-through works correctly"
            ],
            "Full integration test with real minesweeper game": [
                "Opening online minesweeper game",
                "Capturing game board region",
                "Analyzing board grid structure",
                "Classifying all tiles",
                "Calculating probabilities for covered tiles",
                "Displaying overlay with recommendations",
                "Verifying accuracy of predictions",
                "Testing with multiple difficulty levels"
            ],
            "Review and optimize final implementation": [
                "Running code review",
                "Identifying performance bottlenecks",
                "Optimizing image processing speed",
                "Improving grid detection accuracy",
                "Refactoring probability solver",
                "Adding error handling",
                "Documenting final code",
                "Creating user guide"
            ]
        }

        return step_mapping.get(task_content, ["Executing task..."])

    def update_display(self):
        """Update the progress tracker display."""
        current_step = self._get_current_step()
        self.tracker.update_tasks(self.tasks, current_step)
        self._save_state()

    def update_step(self, step_detail: str):
        """Update just the current step detail."""
        self.tracker.update_current_step(step_detail)

    def _get_current_step(self) -> str:
        """Get description of current step."""
        for task in self.tasks:
            if task.status == "in_progress":
                return f"Working on: {task.active_form}"
        return "Waiting for next task..."

    def _save_state(self):
        """Save current workflow state to file."""
        state = {
            "timestamp": datetime.now().isoformat(),
            "tasks": [
                {
                    "content": t.content,
                    "status": t.status,
                    "active_form": t.active_form
                }
                for t in self.tasks
            ],
            "auto_continue": self.auto_continue
        }

        try:
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            print(f"Error saving state: {e}")

    def _load_state(self):
        """Load workflow state from file."""
        if not self.state_file.exists():
            return

        try:
            with open(self.state_file, 'r') as f:
                state = json.load(f)

            # Restore tasks
            if "tasks" in state:
                self.tasks = [Task(**t) for t in state["tasks"]]

            # Restore auto-continue setting
            if "auto_continue" in state:
                self.auto_continue = state["auto_continue"]

        except Exception as e:
            print(f"Error loading state: {e}")


def main():
    """Main entry point."""
    root = tk.Tk()
    manager = WorkflowManager(root)

    # Update window title
    root.title(f"Workflow Manager - {manager.project_name}")

    root.mainloop()


if __name__ == "__main__":
    main()
