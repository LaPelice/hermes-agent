import json

from agent.tool_executor import _cleanup_background_processes_after_kanban_terminal_tool


class _FakeAgent:
    session_id = "session-123"

    def __init__(self):
        self.interrupt_reason = None
        self._interrupt_requested = False

    def interrupt(self, reason):
        self.interrupt_reason = reason
        self._interrupt_requested = True


class _FakeRegistry:
    def __init__(self):
        self.killed = []

    def kill_all(self, task_id=None):
        self.killed.append(task_id)


def test_kanban_block_success_kills_background_processes_for_all_worker_ids(monkeypatch):
    from tools import process_registry as process_registry_module

    registry = _FakeRegistry()
    monkeypatch.setattr(process_registry_module, "process_registry", registry)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_kanban")

    agent = _FakeAgent()

    _cleanup_background_processes_after_kanban_terminal_tool(
        agent,
        function_name="kanban_block",
        function_result=json.dumps({"ok": True, "task_id": "t_kanban"}),
        effective_task_id="effective-task",
    )

    assert registry.killed == ["effective-task", "session-123", "t_kanban"]
    assert agent._interrupt_requested is True
    assert agent.interrupt_reason == "kanban task reached terminal state"


def test_kanban_complete_success_deduplicates_worker_ids(monkeypatch):
    from tools import process_registry as process_registry_module

    registry = _FakeRegistry()
    monkeypatch.setattr(process_registry_module, "process_registry", registry)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "same-id")

    agent = _FakeAgent()
    agent.session_id = "same-id"

    _cleanup_background_processes_after_kanban_terminal_tool(
        agent,
        function_name="kanban_complete",
        function_result={"ok": True},
        effective_task_id="same-id",
    )

    assert registry.killed == ["same-id"]
    assert agent._interrupt_requested is True


def test_kanban_terminal_tool_error_does_not_cleanup_or_interrupt(monkeypatch):
    from tools import process_registry as process_registry_module

    registry = _FakeRegistry()
    monkeypatch.setattr(process_registry_module, "process_registry", registry)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_kanban")

    agent = _FakeAgent()

    _cleanup_background_processes_after_kanban_terminal_tool(
        agent,
        function_name="kanban_block",
        function_result=json.dumps({"error": "could not block"}),
        effective_task_id="effective-task",
    )

    assert registry.killed == []
    assert agent._interrupt_requested is False


def test_non_terminal_kanban_tool_does_not_cleanup_or_interrupt(monkeypatch):
    from tools import process_registry as process_registry_module

    registry = _FakeRegistry()
    monkeypatch.setattr(process_registry_module, "process_registry", registry)
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_kanban")

    agent = _FakeAgent()

    _cleanup_background_processes_after_kanban_terminal_tool(
        agent,
        function_name="kanban_comment",
        function_result=json.dumps({"ok": True}),
        effective_task_id="effective-task",
    )

    assert registry.killed == []
    assert agent._interrupt_requested is False


def test_terminal_kanban_tool_outside_worker_does_not_cleanup_or_interrupt(monkeypatch):
    from tools import process_registry as process_registry_module

    registry = _FakeRegistry()
    monkeypatch.setattr(process_registry_module, "process_registry", registry)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)

    agent = _FakeAgent()

    _cleanup_background_processes_after_kanban_terminal_tool(
        agent,
        function_name="kanban_complete",
        function_result=json.dumps({"ok": True}),
        effective_task_id="effective-task",
    )

    assert registry.killed == []
    assert agent._interrupt_requested is False
