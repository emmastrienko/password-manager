from src.rotation.providers.base import (
    Capability,
    RotationContext,
    RotationOutcome,
    RotationResult,
)


class ManualProvider:
    """Default: an admin changes the password on the site and confirms in the queue."""

    key = "manual"
    capabilities: frozenset[Capability] = frozenset()

    async def rotate(self, ctx: RotationContext) -> RotationResult:
        return RotationResult(RotationOutcome.MANUAL_REQUIRED)


class FakeProvider:
    """Deterministic stand-in for an API provider, used by tests: it "changes" every
    password, except for logins containing `fail`, which it rejects."""

    key = "fake"
    capabilities: frozenset[Capability] = frozenset({Capability.SET_PASSWORD})

    async def rotate(self, ctx: RotationContext) -> RotationResult:
        if "fail" in ctx.login:
            return RotationResult(RotationOutcome.FATAL_ERROR, "The site rejected the password")
        return RotationResult(RotationOutcome.DONE)
