from typing import Literal

from src.schemas import CustomModel


class HealthResponse(CustomModel):
    status: Literal["ok"] = "ok"
