from src.rotation.constants import DEFAULT_PROVIDER
from src.rotation.providers.base import RotationProvider
from src.rotation.providers.builtin import FakeProvider, ManualProvider

_PROVIDERS: dict[str, RotationProvider] = {
    provider.key: provider for provider in (ManualProvider(), FakeProvider())
}


def get_provider(key: str | None) -> RotationProvider:
    """The provider configured for a source; unknown keys fall back to manual rotation,
    so a removed adapter never blocks a password change."""
    return _PROVIDERS.get(key or DEFAULT_PROVIDER) or _PROVIDERS[DEFAULT_PROVIDER]
