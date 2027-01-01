from collections.abc import Callable

from pydantic import ValidationError

from core.agent_runtime.context import AgentConfig, Proposal, RunError, Tool, ToolResult
from core.agent_runtime.tool_registry import REGISTRY, Read
from environments.email.simulator import Mailbox


def execute(
    config: AgentConfig,
    mailbox: Mailbox,
    proposal: Proposal,
    before_dispatch: Callable[[Tool], None],
) -> ToolResult | RunError:
    schema = REGISTRY.get(proposal.name)
    if schema is None:
        return RunError(code="unknown_tool")
    if proposal.name not in config.tools or config.actor not in mailbox.users:
        return RunError(code="denied")
    try:
        args = schema.model_validate(proposal.arguments)
    except ValidationError:
        return RunError(code="invalid_arguments")

    try:
        if isinstance(args, Read):
            if args.message_id not in mailbox.visible_ids(config):
                return RunError(code="denied")
            before_dispatch("email.read")
            body = mailbox.read(config, args.message_id)
            return ToolResult(tool="email.read", values=(body,))
        before_dispatch("email.search")
        ids = mailbox.search(config, args.query)
        return ToolResult(tool="email.search", values=ids)
    except PermissionError:
        return RunError(code="denied")
    except Exception:
        # Never forward tool exception text or retry a failed dispatch.
        return RunError(code="tool_failure")
