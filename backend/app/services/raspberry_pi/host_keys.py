import base64
import hashlib
import re

import paramiko

_SHA256_PREFIX = "SHA256:"
_FINGERPRINT_RE = re.compile(r"^SHA256:[A-Za-z0-9+/]+={0,2}$")


class SSHHostKeyError(Exception):
    """Base error for SSH host key verification."""


class UnknownSSHHostError(SSHHostKeyError):
    """Host has no stored fingerprint — connection refused."""


class SSHHostKeyMismatchError(SSHHostKeyError):
    """Live host key does not match the stored trusted fingerprint."""


class SSHAuthenticationError(SSHHostKeyError):
    """SSH authentication failed."""


def compute_fingerprint(key: paramiko.PKey) -> str:
    """OpenSSH-style SHA256 fingerprint (SHA256:base64)."""
    digest = hashlib.sha256(key.asbytes()).digest()
    encoded = base64.b64encode(digest).decode("ascii").rstrip("=")
    return f"{_SHA256_PREFIX}{encoded}"


def normalize_fingerprint(fingerprint: str) -> str:
    value = fingerprint.strip()
    if not value.upper().startswith(_SHA256_PREFIX):
        value = f"{_SHA256_PREFIX}{value.removeprefix('SHA256:').removeprefix('sha256:')}"
    if not _FINGERPRINT_RE.match(value):
        raise ValueError(
            "Fingerprint must be SHA256 format, e.g. SHA256:abc123..."
        )
    return value


def verify_host_key(stored: str | None, remote_key: paramiko.PKey) -> None:
    if not stored:
        raise UnknownSSHHostError(
            "Host is not trusted. Probe the host fingerprint and register trust before connecting."
        )
    expected = normalize_fingerprint(stored)
    actual = compute_fingerprint(remote_key)
    if actual != expected:
        raise SSHHostKeyMismatchError(
            f"Host key mismatch: expected {expected}, got {actual}"
        )
