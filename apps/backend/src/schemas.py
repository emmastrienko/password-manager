from pydantic import BaseModel, ConfigDict


class CustomModel(BaseModel):
    """Base for every API schema in the project."""

    model_config = ConfigDict(
        populate_by_name=True, from_attributes=True, str_strip_whitespace=True
    )


class ErrorResponse(CustomModel):
    code: str
    message: str
