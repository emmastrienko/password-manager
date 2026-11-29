from src.exceptions import NotFound


class ClientNotFound(NotFound):
    code = "client_not_found"
    message = "Client not found"
