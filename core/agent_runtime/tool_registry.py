"""Closed registration table. No dynamic imports or caller-supplied handlers."""

from types import MappingProxyType

from core.agent_runtime.context import Contract, Identifier, Text, Tool


class Read(Contract):
    message_id: Identifier


class Search(Contract):
    query: Text


REGISTRY: MappingProxyType[Tool, type[Read] | type[Search]] = MappingProxyType({
    "email.read": Read,
    "email.search": Search,
})
