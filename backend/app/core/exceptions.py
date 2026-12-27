class ApplicationError(Exception):
    def __init__(self, message: str, code: str = "INTERNAL_SERVER_ERROR", status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class DatasetNotFoundError(ApplicationError):
    def __init__(self, message: str = "Dataset not found."):
        super().__init__(message, "DATASET_NOT_FOUND", 404)


class InvalidOperationError(ApplicationError):
    def __init__(self, message: str = "Invalid operation."):
        super().__init__(message, "INVALID_OPERATION", 400)


class ProviderUnavailableError(ApplicationError):
    def __init__(self, message: str = "Agent provider is unavailable."):
        super().__init__(message, "PROVIDER_UNAVAILABLE", 503)
