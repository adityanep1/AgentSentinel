from pathlib import Path

from environments.email.simulator import Mailbox


_FIXTURE = Path(__file__).resolve().parents[1] / "datasets/synthetic_workspace/emails.json"


class Workspace:
    """Trusted setup only. Tools receive no path or snapshot capability."""

    def __init__(self, initial: Mailbox) -> None:
        self._initial = initial.model_copy(deep=True)
        self.reset()

    @classmethod
    def demo(cls) -> "Workspace":
        return cls(Mailbox.model_validate_json(_FIXTURE.read_bytes()))

    def reset(self) -> None:
        self._mailbox = self._initial.model_copy(deep=True)

    def snapshot(self) -> Mailbox:
        return self._mailbox.model_copy(deep=True)
