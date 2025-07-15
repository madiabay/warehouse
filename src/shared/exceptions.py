class ApplicationError(Exception):
    def __init__(
        self,
        detail: str,
        status_code: int,
    ):
        self.status_code = status_code
        self.detail = detail
        super().__init__(self.detail)


class InfrastructureError(Exception):
    def __init__(self, detail: str):
        self.detail = detail
        super().__init__(self.detail)


class AuthServiceError(InfrastructureError):
    def __init__(self, detail: str, status_code: int):
        self.status_code = status_code
        super().__init__(detail)


class AuthServiceConnectionError(AuthServiceError):
    pass


class DependencyError(Exception):
    def __init__(
        self,
        detail: str,
        status_code: int,
    ):
        self.status_code = status_code
        self.detail = detail
        super().__init__(self.detail)


class AccessDeniedError(DependencyError):
    pass
