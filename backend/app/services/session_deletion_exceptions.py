class SessionNotFoundError(Exception):
    pass


class SessionForbiddenError(Exception):
    pass


class SessionDeletionError(Exception):
    def __init__(self, message: str, *, step: str) -> None:
        self.step = step
        super().__init__(message)
