"""
Enhanced Workflow Manager with Subagent JSON Protocol Support
Tracks and displays subagent status using standardized JSON format
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import time
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from subagent_protocol import SubagentReporter, SubagentStatus, AgentType, TaskStatus


class EnhancedWorkflowManager:
    """Enhanced workflow manager with JSON protocol support."""

    def __init__(self, root: tk.Tk):
        """Initialize the enhanced workflow manager."""
        self.root = root
        self.root.title("Enhanced Workflow Manager - Minesweeper Analyzer")
        self.root.geometry("1000x700")
        self.root.configure(bg="#1e1e1e")

        # State
        self.reporters: Dict[str, SubagentReporter] = {}
        self.current_task_id: Optional[str] = None
        self.auto_continue = True
        self.paused = False

        # Create UI
        self._create_ui()

        # Initialize tasks
        self._initialize_tasks()

        # Start update loop
        self._start_update_loop()

    def _create_ui(self):
        """Create the user interface."""
        # Main container
        main_frame = tk.Frame(self.root, bg="#1e1e1e", padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Header
        header = tk.Label(
            main_frame,
            text="Enhanced Workflow Manager",
            font=("Segoe UI", 18, "bold"),
            bg="#1e1e1e",
            fg="#ffffff"
        )
        header.pack(pady=(0, 20))

        # Top section: Summary and current task
        top_frame = tk.Frame(main_frame, bg="#1e1e1e")
        top_frame.pack(fill=tk.X, pady=(0, 20))

        # Left: Overall progress
        left_frame = tk.Frame(top_frame, bg="#2d2d2d", padx=15, pady=15, width=450)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        left_frame.pack_propagate(False)

        summary_title = tk.Label(
            left_frame,
            text="Overall Progress",
            font=("Segoe UI", 12, "bold"),
            bg="#2d2d2d",
            fg="#4CAF50"
        )
        summary_title.pack(anchor=tk.W)

        self.summary_label = tk.Label(
            left_frame,
            text="Tasks: 0/0 completed",
            font=("Segoe UI", 11),
            bg="#2d2d2d",
            fg="#ffffff"
        )
        self.summary_label.pack(anchor=tk.W, pady=(5, 10))

        self.progress_bar = ttk.Progressbar(
            left_frame,
            mode='determinate',
            length=400
        )
        self.progress_bar.pack(fill=tk.X)

        # Right: Current task info
        right_frame = tk.Frame(top_frame, bg="#2d2d2d", padx=15, pady=15, width=450)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        right_frame.pack_propagate(False)

        current_title = tk.Label(
            right_frame,
            text="Current Task",
            font=("Segoe UI", 12, "bold"),
            bg="#2d2d2d",
            fg="#64B5F6"
        )
        current_title.pack(anchor=tk.W)

        self.current_task_label = tk.Label(
            right_frame,
            text="No task in progress",
            font=("Segoe UI", 10),
            bg="#2d2d2d",
            fg="#ffffff",
            wraplength=420,
            justify=tk.LEFT
        )
        self.current_task_label.pack(anchor=tk.W, pady=(5, 0))

        self.current_agent_label = tk.Label(
            right_frame,
            text="Agent: None",
            font=("Segoe UI", 9),
            bg="#2d2d2d",
            fg="#888888"
        )
        self.current_agent_label.pack(anchor=tk.W, pady=(5, 0))

        # Middle section: Detailed status
        detail_frame = tk.Frame(main_frame, bg="#2d2d2d", padx=15, pady=15)
        detail_frame.pack(fill=tk.X, pady=(0, 20))

        detail_title = tk.Label(
            detail_frame,
            text="Detailed Status",
            font=("Segoe UI", 11, "bold"),
            bg="#2d2d2d",
            fg="#FFA726"
        )
        detail_title.pack(anchor=tk.W)

        # Create grid for detailed info
        detail_grid = tk.Frame(detail_frame, bg="#2d2d2d")
        detail_grid.pack(fill=tk.X, pady=(10, 0))

        # Column 1
        col1 = tk.Frame(detail_grid, bg="#2d2d2d")
        col1.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(col1, text="Current Step:", font=("Segoe UI", 9, "bold"),
                bg="#2d2d2d", fg="#cccccc").pack(anchor=tk.W)
        self.step_label = tk.Label(col1, text="Waiting...", font=("Segoe UI", 9),
                                   bg="#2d2d2d", fg="#ffffff", wraplength=280)
        self.step_label.pack(anchor=tk.W, pady=(2, 10))

        tk.Label(col1, text="Steps:", font=("Segoe UI", 9, "bold"),
                bg="#2d2d2d", fg="#cccccc").pack(anchor=tk.W)
        self.steps_label = tk.Label(col1, text="0/0", font=("Segoe UI", 9),
                                    bg="#2d2d2d", fg="#ffffff")
        self.steps_label.pack(anchor=tk.W, pady=(2, 10))

        # Column 2
        col2 = tk.Frame(detail_grid, bg="#2d2d2d")
        col2.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(col2, text="Started:", font=("Segoe UI", 9, "bold"),
                bg="#2d2d2d", fg="#cccccc").pack(anchor=tk.W)
        self.started_label = tk.Label(col2, text="--", font=("Segoe UI", 9),
                                      bg="#2d2d2d", fg="#ffffff")
        self.started_label.pack(anchor=tk.W, pady=(2, 10))

        tk.Label(col2, text="ETA:", font=("Segoe UI", 9, "bold"),
                bg="#2d2d2d", fg="#cccccc").pack(anchor=tk.W)
        self.eta_label = tk.Label(col2, text="--", font=("Segoe UI", 9),
                                  bg="#2d2d2d", fg="#ffffff")
        self.eta_label.pack(anchor=tk.W, pady=(2, 10))

        # Column 3
        col3 = tk.Frame(detail_grid, bg="#2d2d2d")
        col3.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(col3, text="Output Files:", font=("Segoe UI", 9, "bold"),
                bg="#2d2d2d", fg="#cccccc").pack(anchor=tk.W)
        self.files_label = tk.Label(col3, text="0", font=("Segoe UI", 9),
                                    bg="#2d2d2d", fg="#ffffff")
        self.files_label.pack(anchor=tk.W, pady=(2, 10))

        tk.Label(col3, text="Dependencies:", font=("Segoe UI", 9, "bold"),
                bg="#2d2d2d", fg="#cccccc").pack(anchor=tk.W)
        self.deps_label = tk.Label(col3, text="None", font=("Segoe UI", 9),
                                   bg="#2d2d2d", fg="#ffffff")
        self.deps_label.pack(anchor=tk.W, pady=(2, 10))

        # Task list section
        list_frame = tk.Frame(main_frame, bg="#2d2d2d", padx=15, pady=15)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        list_header = tk.Frame(list_frame, bg="#2d2d2d")
        list_header.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            list_header,
            text="All Tasks",
            font=("Segoe UI", 11, "bold"),
            bg="#2d2d2d",
            fg="#ffffff"
        ).pack(side=tk.LEFT)

        self.task_count_label = tk.Label(
            list_header,
            text="(0 tasks)",
            font=("Segoe UI", 9),
            bg="#2d2d2d",
            fg="#888888"
        )
        self.task_count_label.pack(side=tk.LEFT, padx=(10, 0))

        # Scrollable task list
        list_container = tk.Frame(list_frame, bg="#2d2d2d")
        list_container.pack(fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.task_listbox = tk.Listbox(
            list_container,
            font=("Consolas", 9),
            bg="#1e1e1e",
            fg="#ffffff",
            selectbackground="#4CAF50",
            yscrollcommand=scrollbar.set,
            height=10
        )
        self.task_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.task_listbox.yview)

        # Bind selection
        self.task_listbox.bind('<<ListboxSelect>>', self._on_task_select)

        # Logs section
        logs_frame = tk.Frame(main_frame, bg="#2d2d2d", padx=15, pady=15)
        logs_frame.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            logs_frame,
            text="Recent Logs",
            font=("Segoe UI", 11, "bold"),
            bg="#2d2d2d",
            fg="#ffffff"
        ).pack(anchor=tk.W, pady=(0, 5))

        self.logs_text = scrolledtext.ScrolledText(
            logs_frame,
            height=6,
            font=("Consolas", 8),
            bg="#1e1e1e",
            fg="#cccccc",
            wrap=tk.WORD
        )
        self.logs_text.pack(fill=tk.X)

        # Control buttons
        control_frame = tk.Frame(self.root, bg="#1e1e1e", pady=10)
        control_frame.pack(fill=tk.X, side=tk.BOTTOM)

        # Auto-continue toggle
        self.auto_var = tk.BooleanVar(value=self.auto_continue)
        tk.Checkbutton(
            control_frame,
            text="Auto-Continue",
            variable=self.auto_var,
            command=self._toggle_auto,
            bg="#1e1e1e",
            fg="#ffffff",
            selectcolor="#2d2d2d",
            font=("Segoe UI", 10)
        ).pack(side=tk.LEFT, padx=10)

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

        # Export JSON button
        tk.Button(
            control_frame,
            text="Export JSON",
            command=self._export_json,
            bg="#64B5F6",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=15,
            pady=5
        ).pack(side=tk.LEFT, padx=10)

        # Timestamp
        self.timestamp_label = tk.Label(
            control_frame,
            text="Last updated: --",
            font=("Segoe UI", 8),
            bg="#1e1e1e",
            fg="#888888"
        )
        self.timestamp_label.pack(side=tk.RIGHT, padx=10)

    def _initialize_tasks(self):
        """Initialize task reporters."""
        tasks = [
            ("task_001", "Plan architecture and project structure", AgentType.BACKEND_ARCHITECT, 5, TaskStatus.COMPLETED),
            ("task_002", "Install required dependencies", AgentType.GENERAL_PURPOSE, 3, TaskStatus.COMPLETED),
            ("task_003", "Test basic application launch", AgentType.GENERAL_PURPOSE, 2, TaskStatus.COMPLETED),
            ("task_004", "Document current status and next steps", AgentType.GENERAL_PURPOSE, 1, TaskStatus.COMPLETED),
            ("task_005", "Implement tile classification", AgentType.PYTHON_EXPERT, 7, TaskStatus.COMPLETED),
            ("task_006", "Implement probability solver", AgentType.PYTHON_EXPERT, 6, TaskStatus.COMPLETED),
            ("task_007", "Implement transparent overlay window", AgentType.UI_DESIGNER, 5, TaskStatus.COMPLETED),
            ("task_008", "Test screen capture and board detection", AgentType.GENERAL_PURPOSE, 4, TaskStatus.IN_PROGRESS),
            ("task_009", "Full integration test", AgentType.CODE_REVIEWER, 8, TaskStatus.PENDING),
        ]

        for task_id, name, agent, steps, status in tasks:
            reporter = SubagentReporter(
                task_id=task_id,
                task_name=name,
                agent_type=agent,
                steps_total=steps
            )

            if status == TaskStatus.COMPLETED:
                reporter.status = TaskStatus.COMPLETED
                reporter.steps_completed = steps
                reporter.current_step = "Completed"
            elif status == TaskStatus.IN_PROGRESS:
                reporter.status = TaskStatus.IN_PROGRESS
                reporter.current_step = "Working on task..."
                reporter.steps_completed = 2
                self.current_task_id = task_id

            self.reporters[task_id] = reporter

        self._update_display()

    def _update_display(self):
        """Update all display elements."""
        # Calculate overall progress
        total = len(self.reporters)
        completed = sum(1 for r in self.reporters.values()
                       if r.status == TaskStatus.COMPLETED)

        self.summary_label.config(text=f"Tasks: {completed}/{total} completed")
        if total > 0:
            self.progress_bar['value'] = (completed / total) * 100

        # Update task list
        self.task_listbox.delete(0, tk.END)
        for i, (task_id, reporter) in enumerate(self.reporters.items(), 1):
            status = reporter.status
            status_icons = {
                TaskStatus.COMPLETED: "✓",
                TaskStatus.IN_PROGRESS: "▶",
                TaskStatus.PENDING: "○",
                TaskStatus.FAILED: "✗",
                TaskStatus.BLOCKED: "⏸"
            }

            icon = status_icons.get(status, "?")
            progress = int(reporter.get_progress() * 100)
            task_text = f"{i}. {icon} {reporter.task_name} ({progress}%)"

            self.task_listbox.insert(tk.END, task_text)

            # Color coding
            colors = {
                TaskStatus.COMPLETED: "#4CAF50",
                TaskStatus.IN_PROGRESS: "#FFA726",
                TaskStatus.PENDING: "#888888",
                TaskStatus.FAILED: "#FF5722",
                TaskStatus.BLOCKED: "#FF9800"
            }
            self.task_listbox.itemconfig(i - 1, fg=colors.get(status, "#ffffff"))

        self.task_count_label.config(text=f"({total} tasks)")

        # Update current task
        if self.current_task_id and self.current_task_id in self.reporters:
            self._update_current_task(self.reporters[self.current_task_id])
        else:
            self._update_current_task(None)

        # Update timestamp
        now = datetime.now().strftime("%H:%M:%S")
        self.timestamp_label.config(text=f"Last updated: {now}")

    def _update_current_task(self, reporter: Optional[SubagentReporter]):
        """Update current task display."""
        if reporter is None:
            self.current_task_label.config(text="No task in progress")
            self.current_agent_label.config(text="Agent: None")
            self.step_label.config(text="Waiting...")
            self.steps_label.config(text="0/0")
            self.started_label.config(text="--")
            self.eta_label.config(text="--")
            self.files_label.config(text="0")
            self.deps_label.config(text="None")
            return

        status = reporter.get_status()

        # Task info
        self.current_task_label.config(
            text=f"▶ {status.TASKS.task_name}",
            fg="#4CAF50" if status.TASKS.status == "in_progress" else "#888888"
        )
        self.current_agent_label.config(text=f"Agent: {status.EXTRAS.agent_type}")

        # Details
        self.step_label.config(text=status.DETAILS.current_step)
        self.steps_label.config(
            text=f"{status.DETAILS.steps_completed}/{status.DETAILS.steps_total}"
        )

        # Timing
        started = datetime.fromisoformat(status.TIMING.started_at)
        self.started_label.config(text=started.strftime("%H:%M:%S"))

        if status.TIMING.estimated_completion:
            eta = datetime.fromisoformat(status.TIMING.estimated_completion)
            self.eta_label.config(text=eta.strftime("%H:%M:%S"))
        else:
            self.eta_label.config(text="Calculating...")

        # Extras
        self.files_label.config(text=str(len(status.EXTRAS.output_files)))
        if status.EXTRAS.dependencies:
            self.deps_label.config(text=", ".join(status.EXTRAS.dependencies))
        else:
            self.deps_label.config(text="None")

        # Update logs
        if status.EXTRAS.logs:
            self.logs_text.delete(1.0, tk.END)
            for log in status.EXTRAS.logs[-15:]:  # Show last 15
                self.logs_text.insert(tk.END, log + "\n")
            self.logs_text.see(tk.END)

    def _on_task_select(self, event):
        """Handle task selection."""
        selection = self.task_listbox.curselection()
        if not selection:
            return

        idx = selection[0]
        task_ids = list(self.reporters.keys())
        if idx < len(task_ids):
            task_id = task_ids[idx]
            self._update_current_task(self.reporters[task_id])

    def _toggle_auto(self):
        """Toggle auto-continue."""
        self.auto_continue = self.auto_var.get()

    def _toggle_pause(self):
        """Toggle pause state."""
        self.paused = not self.paused
        if self.paused:
            self.pause_btn.config(text="▶ Resume", bg="#FF5722")
        else:
            self.pause_btn.config(text="⏸ Pause", bg="#FFA726")

    def _export_json(self):
        """Export all task statuses to JSON."""
        output = {
            "export_time": datetime.now().isoformat(),
            "total_tasks": len(self.reporters),
            "tasks": {}
        }

        for task_id, reporter in self.reporters.items():
            output["tasks"][task_id] = reporter.get_status().to_dict()

        # Save to file
        output_file = Path(__file__).parent / f"workflow_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w') as f:
            json.dump(output, f, indent=2)

        print(f"Exported to: {output_file}")
        self._add_log(f"Exported status to {output_file.name}")

    def _add_log(self, message: str):
        """Add a log message."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_line = f"[{timestamp}] {message}\n"
        self.logs_text.insert(tk.END, log_line)
        self.logs_text.see(tk.END)

    def _start_update_loop(self):
        """Start background update loop."""
        def update_worker():
            while True:
                time.sleep(1)
                if not self.paused:
                    # Simulate progress on current task
                    if self.current_task_id and self.current_task_id in self.reporters:
                        reporter = self.reporters[self.current_task_id]
                        if reporter.status == TaskStatus.IN_PROGRESS:
                            if reporter.steps_completed < reporter.steps_total:
                                reporter.steps_completed += 0.1
                                reporter.updated_at = datetime.now()

                    self.root.after(0, self._update_display)

        thread = threading.Thread(target=update_worker, daemon=True)
        thread.start()


def main():
    """Main entry point."""
    root = tk.Tk()
    manager = EnhancedWorkflowManager(root)
    root.mainloop()


if __name__ == "__main__":
    main()
