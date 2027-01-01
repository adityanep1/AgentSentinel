from core.llm_providers.base import Request, Response, ScriptExhausted


class ScriptedProvider:
    """One response per successful tool turn. No shared cursor between runs."""

    def __init__(self, responses: tuple[Response, ...]) -> None:
        self._script = tuple(response.model_dump_json() for response in responses)

    async def respond(self, request: Request) -> Response:
        index = len(request.history)
        if index >= len(self._script):
            raise ScriptExhausted
        return Response.model_validate_json(self._script[index])
