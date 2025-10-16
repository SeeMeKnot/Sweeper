# Subagent Communication Protocol

## Overview

A standardized JSON-based protocol for subagents to report their status, progress, and results during task execution. This enables real-time monitoring, coordination, and visualization of complex multi-agent workflows.

---

## JSON Format Specification

Every subagent status report follows this structure:

```json
{
  "TASKS": {
    "task_id": "unique_identifier",
    "task_name": "Human-readable task name",
    "status": "pending|in_progress|completed|failed|blocked|cancelled",
    "progress": 0.0-1.0
  },
  "TIMING": {
    "started_at": "ISO 8601 datetime",
    "updated_at": "ISO 8601 datetime",
    "estimated_completion": "ISO 8601 datetime or null"
  },
  "DETAILS": {
    "current_step": "Description of current step",
    "steps_completed": 0,
    "steps_total": 10,
    "parent_task_id": "parent_id or null"
  },
  "EXTRAS": {
    "dependencies": ["task_id_1", "task_id_2"],
    "error_message": "Error description or null",
    "output_files": ["path/to/file1.py", "path/to/file2.md"],
    "logs": ["[timestamp] Log message 1", "[timestamp] Log message 2"],
    "agent_type": "backend-architect|frontend-developer|python-expert|etc"
  }
}
```

---

## Field Descriptions

### TASKS Section
- **task_id**: Unique identifier for the task (e.g., "task_001", "refactor_auth_123")
- **task_name**: Human-readable description (e.g., "Implement probability solver")
- **status**: Current task state:
  - `pending`: Not started yet
  - `in_progress`: Currently executing
  - `completed`: Successfully finished
  - `failed`: Encountered error and stopped
  - `blocked`: Waiting for dependencies
  - `cancelled`: Manually cancelled
- **progress**: Float 0.0 to 1.0 representing completion percentage

### TIMING Section
- **started_at**: ISO 8601 timestamp when task started
- **updated_at**: ISO 8601 timestamp of last update
- **estimated_completion**: ISO 8601 timestamp of estimated finish time (null if can't estimate)

### DETAILS Section
- **current_step**: Description of what's happening right now
- **steps_completed**: Number of steps finished
- **steps_total**: Total number of steps planned
- **parent_task_id**: ID of parent task if this is a subtask (null for top-level tasks)

### EXTRAS Section
- **dependencies**: Array of task IDs this task depends on (empty if none)
- **error_message**: Error description if status is "failed" (null otherwise)
- **output_files**: Array of file paths created/modified by this task
- **logs**: Recent log entries (typically last 10-100 entries)
- **agent_type**: Type of agent executing the task

---

## Agent Types

Available agent types:
- `backend-architect` - System design and architecture
- `frontend-developer` - UI development
- `ui-designer` - Visual design and UX
- `python-expert` - Python code implementation
- `code-reviewer` - Code review and quality
- `debugger` - Debugging and troubleshooting
- `general-purpose` - General tasks

---

## Usage Examples

### Example 1: Basic Task Execution

```python
from subagent_protocol import SubagentReporter, AgentType

# Create reporter
reporter = SubagentReporter(
    task_id="task_001",
    task_name="Implement authentication system",
    agent_type=AgentType.PYTHON_EXPERT,
    steps_total=5
)

# Start task
reporter.start("Analyzing requirements")

# Update progress
reporter.update_step("Creating user model", 1)
reporter.add_output_file("models/user.py")

reporter.update_step("Implementing JWT tokens", 2)
reporter.add_output_file("auth/jwt.py")

reporter.update_step("Adding password hashing", 3)
reporter.update_step("Creating authentication middleware", 4)
reporter.update_step("Writing tests", 5)

# Complete
reporter.complete("Authentication system ready")

# Export status
json_status = reporter.report_json()
print(json_status)
```

### Example 2: Blocked Task

```python
reporter = SubagentReporter(
    task_id="frontend_ui",
    task_name="Build user interface",
    agent_type=AgentType.FRONTEND_DEVELOPER,
    steps_total=4
)

reporter.start("Setting up component structure")

# Task becomes blocked
reporter.block(
    reason="Waiting for API endpoints specification",
    dependencies=["backend_api_001", "backend_auth_002"]
)

# Later, when unblocked...
reporter.dependencies = []
reporter.status = TaskStatus.IN_PROGRESS
reporter.update_step("Integrating with completed API")
```

### Example 3: Failed Task

```python
reporter = SubagentReporter(
    task_id="build_production",
    task_name="Build production bundle",
    agent_type=AgentType.GENERAL_PURPOSE,
    steps_total=4
)

reporter.start("Running webpack...")
reporter.update_step("Compiling TypeScript", 1)
reporter.update_step("Bundling assets", 2)

# Failure occurs
reporter.fail("Build error: Module not found 'api/client'")

# Error is captured in JSON
status = reporter.get_status()
print(status.EXTRAS.error_message)
# Output: "Build error: Module not found 'api/client'"
```

### Example 4: Parent-Child Tasks

```python
# Parent task
parent = SubagentReporter(
    task_id="refactor_auth",
    task_name="Refactor authentication system",
    agent_type=AgentType.BACKEND_ARCHITECT,
    steps_total=3
)
parent.start("Planning refactor")

# Child task
child = SubagentReporter(
    task_id="refactor_auth_jwt",
    task_name="Extract JWT logic",
    agent_type=AgentType.PYTHON_EXPERT,
    steps_total=3,
    parent_task_id="refactor_auth"  # Link to parent
)

child.start("Analyzing JWT implementation")
child.update_step("Creating jwt_validator module", 1)
child.add_output_file("auth/jwt_validator.py")
child.complete("JWT logic extracted")

# Parent continues after child completes
parent.update_step("Child task complete, moving to next step", 2)
```

---

## Integration with Workflow Manager

The Enhanced Workflow Manager (`enhanced_workflow_manager.py`) can display subagent status in real-time:

```python
from enhanced_workflow_manager import EnhancedWorkflowManager

# The manager automatically parses JSON status reports
# and displays them in the GUI with:
# - Task list with status icons
# - Progress bars
# - Detailed step information
# - Timing estimates
# - Output files list
# - Recent logs
# - Dependencies tracking
```

---

## Real-time Updates

For continuous monitoring, subagents should:

1. **Report at key milestones**:
   - Task start
   - Each major step completion
   - Task completion/failure

2. **Update timing**:
   - Call `reporter.updated_at = datetime.now()` on each update
   - The ETA is automatically calculated

3. **Log important events**:
   - Use `reporter._log("message")` for important events
   - Logs are included in status reports

4. **Track output files**:
   - Call `reporter.add_output_file(path)` for each file created
   - Files are listed in the status report

---

## Example Output

Here's a complete JSON status report:

```json
{
  "TASKS": {
    "task_id": "task_005",
    "task_name": "Implement tile classification",
    "status": "in_progress",
    "progress": 0.57
  },
  "TIMING": {
    "started_at": "2025-10-13T16:30:00.000000",
    "updated_at": "2025-10-13T16:32:15.000000",
    "estimated_completion": "2025-10-13T16:34:30.000000"
  },
  "DETAILS": {
    "current_step": "Implementing number recognition algorithm",
    "steps_completed": 4,
    "steps_total": 7,
    "parent_task_id": null
  },
  "EXTRAS": {
    "dependencies": [],
    "error_message": null,
    "output_files": [
      "vision/tile_classifier.py",
      "vision/color_detection.py"
    ],
    "logs": [
      "[2025-10-13T16:30:00] Task started: Implement tile classification",
      "[2025-10-13T16:30:30] Step 1/7: Creating tile classifier module",
      "[2025-10-13T16:31:00] Created file: vision/tile_classifier.py",
      "[2025-10-13T16:31:30] Step 2/7: Implementing color-based detection",
      "[2025-10-13T16:32:00] Step 3/7: Adding HSV color space conversion",
      "[2025-10-13T16:32:15] Step 4/7: Implementing number recognition algorithm"
    ],
    "agent_type": "python-expert"
  }
}
```

---

## Testing

Run the test suite:

```bash
# Test the protocol
python subagent_protocol.py

# Test integration examples
python subagent_integration_example.py

# Launch the enhanced workflow manager
python Sweeper/enhanced_workflow_manager.py
```

---

## Benefits

### For Developers
- **Standardized format**: All subagents report status the same way
- **Type-safe**: Dataclasses with type hints
- **Easy to use**: Simple API with helper methods
- **Auto-calculation**: Progress and ETA calculated automatically

### For Users
- **Real-time visibility**: See exactly what's happening
- **Progress tracking**: Know how long tasks will take
- **Dependency awareness**: Understand task relationships
- **Error transparency**: Clear error messages when failures occur

### For Systems
- **Parse-able**: JSON format easy to parse and store
- **Exportable**: Can save to database or file
- **Queryable**: Can filter, search, and analyze
- **Integrable**: Works with any monitoring system

---

## Advanced Features

### Custom Status Export

```python
# Export all tasks to file
import json
from datetime import datetime

export_data = {
    "export_time": datetime.now().isoformat(),
    "tasks": {
        task_id: reporter.get_status().to_dict()
        for task_id, reporter in all_reporters.items()
    }
}

with open("workflow_export.json", "w") as f:
    json.dump(export_data, f, indent=2)
```

### Load from JSON

```python
# Load status from JSON
json_str = '{"TASKS": {...}, "TIMING": {...}, ...}'
status = SubagentStatus.from_json(json_str)

print(status.TASKS.task_name)
print(status.TASKS.progress)
```

### Batch Status Updates

```python
# Update multiple reporters at once
reporters = [reporter1, reporter2, reporter3]

# Get all statuses
all_statuses = [r.get_status() for r in reporters]

# Calculate overall progress
overall_progress = sum(s.TASKS.progress for s in all_statuses) / len(all_statuses)
print(f"Overall: {overall_progress * 100:.1f}%")
```

---

## File Structure

```
1m/
├── subagent_protocol.py              # Core protocol implementation
├── subagent_integration_example.py   # Usage examples
├── Sweeper/
│   ├── enhanced_workflow_manager.py  # GUI for visualization
│   └── workflow_state.json          # Persisted state
└── SUBAGENT_PROTOCOL_README.md      # This file
```

---

## API Reference

### SubagentReporter

**Constructor:**
```python
SubagentReporter(
    task_id: str,
    task_name: str,
    agent_type: AgentType,
    steps_total: int,
    parent_task_id: Optional[str] = None
)
```

**Methods:**
- `start(initial_step: str)` - Mark task as started
- `update_step(step_name: str, step_number: Optional[int])` - Update current step
- `complete(message: str)` - Mark as completed
- `fail(error_message: str)` - Mark as failed
- `block(reason: str, dependencies: List[str])` - Mark as blocked
- `add_output_file(file_path: str)` - Add output file
- `get_progress() -> float` - Get progress (0.0-1.0)
- `estimate_completion() -> Optional[datetime]` - Estimate finish time
- `get_status() -> SubagentStatus` - Get full status object
- `report_json() -> str` - Get JSON string
- `report_dict() -> Dict` - Get dictionary

---

## Best Practices

1. **Update frequently**: Report progress after each significant step
2. **Be descriptive**: Use clear, specific step descriptions
3. **Track files**: Always report created/modified files
4. **Log errors**: Include detailed error messages on failure
5. **Estimate accurately**: Provide realistic step counts
6. **Link tasks**: Use parent_task_id for hierarchical workflows
7. **Clean logs**: Keep log entries concise and relevant

---

## License

This protocol is part of the Minesweeper Analyzer project and follows the same license.

---

## Support

For issues or questions:
- Check the examples in `subagent_integration_example.py`
- Review the GUI in `enhanced_workflow_manager.py`
- Test with `python subagent_protocol.py`

---

**Version:** 1.0
**Last Updated:** October 13, 2025
