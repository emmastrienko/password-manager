from src.exceptions import Conflict, NotFound, PermissionDenied


class UserNotFound(NotFound):
    code = "user_not_found"
    message = "User not found"


class LoginTaken(Conflict):
    code = "login_taken"
    message = "Login is already in use"


class CannotModifySelf(PermissionDenied):
    code = "cannot_modify_self"
    message = "Admins cannot block, demote or delete their own account"


class LastAdmin(Conflict):
    code = "last_admin"
    message = "The last active admin cannot be blocked, demoted or deleted"


class UserOffboarded(Conflict):
    code = "user_offboarded"
    message = "Offboarded users cannot be changed"


class PhotoNotFound(NotFound):
    code = "photo_not_found"
    message = "User has no photo"
