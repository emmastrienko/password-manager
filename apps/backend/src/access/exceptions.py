from src.exceptions import NotFound


class AccessNotFound(NotFound):
    code = "access_not_found"
    message = "The user has no such access"
