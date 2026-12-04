"""Problems that stop the whole program."""


class InputError(Exception):
    """The user gave us something we cannot use at all. Said in one sentence."""


class SendError(Exception):
    """A request to the mail server failed. status is None when no answer came."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status
