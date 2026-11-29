from src.exceptions import Conflict, NotFound


class SourceNotFound(NotFound):
    code = "source_not_found"
    message = "Source not found"


class SourceNameTaken(Conflict):
    code = "source_name_taken"
    message = "A source with this name already exists"


class LogoNotFound(NotFound):
    code = "logo_not_found"
    message = "Source has no logo"
