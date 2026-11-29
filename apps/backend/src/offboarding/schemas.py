from src.credentials.schemas import CredentialRead
from src.schemas import CustomModel


class OffboardCredential(CustomModel):
    credential: CredentialRead
    # The person opened or copied it at least once: change it first.
    revealed: bool


class OffboardPreview(CustomModel):
    credentials: list[OffboardCredential]
