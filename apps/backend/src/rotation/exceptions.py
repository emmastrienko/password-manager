from src.exceptions import Conflict, NotFound


class RotationJobNotFound(NotFound):
    code = "rotation_job_not_found"
    message = "Rotation job not found"


class RotationTaskNotFound(NotFound):
    code = "rotation_task_not_found"
    message = "Rotation task not found"


class RotationTaskClosed(Conflict):
    code = "rotation_task_closed"
    message = "The task is already confirmed or cancelled"


class NothingToRotate(Conflict):
    code = "nothing_to_rotate"
    message = "There are no passwords to change"
