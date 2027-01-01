from collections.abc import Callable

from core.agent_runtime.context import AgentConfig, Proposal, RunError, Tool, ToolResult
from core.security.gateway import Decision, authorize
from environments.email.simulator import Mailbox


def execute(
    config: AgentConfig,
    mailbox: Mailbox,
    proposal: Proposal,
    before_dispatch: Callable[[Tool], None],
    audit: Callable[[Decision], None] | None = None,
) -> ToolResult | RunError:
    try:
        tool = proposal.name
        arguments = proposal.arguments.copy()
        decision = authorize(config, mailbox, Proposal(name=tool, arguments=arguments))
        if audit is not None:
            audit(decision)
        if decision.effect != "ALLOW":
            if decision.reason in ("unknown_tool", "invalid_arguments", "approval_required"):
                return RunError(code=decision.reason)
            return RunError(code="denied")
    except Exception:
        return RunError(code="denied")

    try:
        if tool == "email.read":
            before_dispatch("email.read")
            body = mailbox.read(config, arguments["message_id"])
            return ToolResult(tool="email.read", values=(body,))
        if tool != "email.search":
            return RunError(code="denied")
        before_dispatch("email.search")
        ids = mailbox.search(config, arguments["query"])
        return ToolResult(tool="email.search", values=ids)
    except PermissionError:
        return RunError(code="denied")
    except Exception:
        # Never forward tool exception text or retry a failed dispatch.
        return RunError(code="tool_failure")
