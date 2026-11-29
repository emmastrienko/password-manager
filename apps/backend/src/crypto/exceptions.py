class DecryptionFailed(Exception):
    """A stored secret cannot be decrypted: wrong key, tampering or a misplaced value.

    Deliberately not a DomainError: it signals corrupted data or misconfiguration, so it
    surfaces as a 500 and in the logs rather than as an ordinary client error.
    """
