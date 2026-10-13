"""Owner-only, single-registration SIWC session for the local synthetic runner.

The file backend is opt-in at ``auth connect --storage-file``. It is never used
by the Hermes service or Case worker. Tokens are never passed in argv or logs.
"""

from __future__ import annotations

import fcntl
import json
import os
import stat
import time
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from hermes.app.llm.siwc import AccessGrant, PINNED_MODEL, PUBLIC_BASE_URL
from hermes.app.llm.siwc_local_oauth import AUTH_ORIGIN, RESOURCE, TOKEN, OAuthStop, Registration


REQUIRED_SCOPES = frozenset({"openid", "profile", "email", "offline_access",
                             "resource.invoke", "chatgpt.tokens.use.direct"})
MAX_FILE = 16_384
REFRESH_LIFETIME = 30 * 24 * 3600


@dataclass(frozen=True)
class Session:
    version: int
    state: str
    host_id: str
    client_id: str
    issuer: str
    subject: str
    scopes: list[str]
    access_token: str
    refresh_token: str
    id_token: str
    access_expires_at: float
    earliest_refresh_at: float
    refresh_expires_at: float

    def validate(self, registration: Registration) -> None:
        if (type(self.version) is not int or self.version != 1
                or self.state not in {"CONNECTED", "REAUTH_REQUIRED"}
                or self.host_id != registration.host_id
                or self.client_id != registration.client_id
                or self.issuer != AUTH_ORIGIN
                or not isinstance(self.subject, str) or not self.subject or len(self.subject) > 500
                or not isinstance(self.scopes, list) or len(self.scopes) > 16
                or any(not isinstance(s, str) or len(s) > 100 for s in self.scopes)
                or not REQUIRED_SCOPES.issubset(self.scopes)
                or any(type(v) not in (int, float) or v < 0 for v in (
                    self.access_expires_at, self.earliest_refresh_at, self.refresh_expires_at))):
            raise OAuthStop("SIWC_SESSION_INVALID")
        values = (self.access_token, self.refresh_token, self.id_token)
        if any(not isinstance(v, str) or len(v) > 12_000 or "\x00" in v for v in values):
            raise OAuthStop("SIWC_SESSION_INVALID")
        if self.state == "CONNECTED" and any(not v for v in values):
            raise OAuthStop("SIWC_SESSION_INVALID")
        if self.state == "REAUTH_REQUIRED" and any(values):
            raise OAuthStop("SIWC_SESSION_INVALID")


class SessionStore:
    def __init__(self, registration: Registration, directory: Path | None = None) -> None:
        self.registration = registration
        self.directory = directory or Path.home() / ".config/medvision-siwc-p1b"
        self.path = self.directory / "session.json"
        self.lock_path = self.directory / "session.lock"

    def _directory(self) -> None:
        try:
            info = os.lstat(self.directory)
        except FileNotFoundError:
            raise OAuthStop("SIWC_SESSION_DIR_MISSING") from None
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o700):
            raise OAuthStop("SIWC_SESSION_DIR_UNSAFE")

    @contextmanager
    def locked(self) -> Iterator[None]:
        self._directory()
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(self.lock_path, flags, 0o600)
        except OSError:
            raise OAuthStop("SIWC_SESSION_LOCK_UNSAFE") from None
        try:
            info = os.fstat(descriptor)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600):
                raise OAuthStop("SIWC_SESSION_LOCK_UNSAFE")
            deadline = time.monotonic() + 10
            while True:
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise OAuthStop("SIWC_SESSION_BUSY") from None
                    time.sleep(0.05)
            yield
        finally:
            os.close(descriptor)

    def read_locked(self) -> Session | None:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(self.path, flags)
        except FileNotFoundError:
            return None
        except OSError:
            raise OAuthStop("SIWC_SESSION_FILE_UNSAFE") from None
        try:
            info = os.fstat(descriptor)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > MAX_FILE):
                raise OAuthStop("SIWC_SESSION_FILE_UNSAFE")
            raw = os.read(descriptor, MAX_FILE + 1)
        finally:
            os.close(descriptor)
        try:
            value = json.loads(raw)
            if not isinstance(value, dict) or set(value) != set(Session.__dataclass_fields__):
                raise ValueError
            session = Session(**value)
            session.validate(self.registration)
            return session
        except (ValueError, TypeError):
            raise OAuthStop("SIWC_SESSION_INVALID") from None

    def read_optional(self) -> Session | None:
        """Read an existing session without creating a lock for a disconnected user."""
        self._directory()
        try:
            os.lstat(self.path)
        except FileNotFoundError:
            return None
        except OSError:
            raise OAuthStop("SIWC_SESSION_FILE_UNSAFE") from None
        with self.locked():
            return self.read_locked()

    def write_locked(self, session: Session) -> None:
        session.validate(self.registration)
        self._directory()
        if self.path.is_symlink():
            raise OAuthStop("SIWC_SESSION_FILE_UNSAFE")
        raw = json.dumps(asdict(session), separators=(",", ":"), sort_keys=True).encode()
        if len(raw) > MAX_FILE:
            raise OAuthStop("SIWC_SESSION_INVALID")
        temporary = self.directory / (".session-" + uuid.uuid4().hex)
        descriptor = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY |
                             getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
            directory_fd = os.open(self.directory, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass

    def remove_locked(self) -> None:
        if self.path.is_symlink():
            raise OAuthStop("SIWC_SESSION_FILE_UNSAFE")
        self.path.unlink(missing_ok=True)
        directory_fd = os.open(self.directory, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)

    def status(self) -> str:
        session = self.read_optional()
        if session is None:
            return "DISCONNECTED"
        if session.state != "CONNECTED" or time.time() >= session.refresh_expires_at:
            return "REAUTH_REQUIRED"
        if time.time() + 90 >= session.access_expires_at:
            return "REFRESH_DUE"
        return "CONNECTED"


def session_from_exchange(registration: Registration, subject: str,
                          token: dict, *, now: float | None = None) -> Session:
    now = time.time() if now is None else now
    scopes = token.get("scope")
    lifespan = token.get("expires_in")
    earliest = token.get("earliest_refresh_at", now)
    if isinstance(earliest, str):
        try:
            earliest = datetime.fromisoformat(earliest.replace("Z", "+00:00")).timestamp()
        except ValueError:
            raise OAuthStop("PERSISTENT_SESSION_UNAVAILABLE") from None
    if (token.get("token_type") != "Bearer" or not isinstance(scopes, str)
            or type(lifespan) is not int or not 60 < lifespan <= 86400
            or type(earliest) not in (int, float) or earliest < 0
            or not all(isinstance(token.get(key), str) and token[key]
                       for key in ("access_token", "refresh_token", "id_token"))):
        raise OAuthStop("PERSISTENT_SESSION_UNAVAILABLE")
    if not REQUIRED_SCOPES.issubset(set(scopes.split())):
        raise OAuthStop("PERSISTENT_SESSION_UNAVAILABLE")
    result = Session(1, "CONNECTED", registration.host_id, registration.client_id,
                     AUTH_ORIGIN, subject, sorted(set(scopes.split())),
                     token["access_token"], token["refresh_token"], token["id_token"],
                     now + lifespan, float(earliest), now + REFRESH_LIFETIME)
    result.validate(registration)
    return result


def _grant(session: Session) -> AccessGrant:
    grant = AccessGrant(session.access_token, frozenset(session.scopes), PINNED_MODEL,
                        PUBLIC_BASE_URL, True, True,
                        datetime.fromtimestamp(session.access_expires_at - 30, timezone.utc))
    grant.validate()
    return grant


def acquire_grant(store: SessionStore, client: object, *, now: float | None = None) -> AccessGrant:
    """Refresh under an interprocess lock; never enter browser OAuth here."""
    import httpx
    from hermes.app.llm.siwc_local_oauth import (_bounded_json, _discovery,
                                                 _verify_identity, verify_access_token)

    now = time.time() if now is None else now
    with store.locked():
        session = store.read_locked()
        if session is None or session.state != "CONNECTED" or now >= session.refresh_expires_at:
            raise OAuthStop("SIWC_REAUTH_REQUIRED")
        if now + 90 < session.access_expires_at:
            return _grant(session)
        if now < session.earliest_refresh_at:
            raise OAuthStop("SIWC_REFRESH_NOT_YET_ALLOWED")
        try:
            response = client.post(TOKEN, data={
                "grant_type": "refresh_token", "client_id": session.client_id,
                "refresh_token": session.refresh_token, "resource": RESOURCE,
            })
        except httpx.TransportError:
            raise OAuthStop("SIWC_REFRESH_NETWORK_RETRYABLE") from None
        if response.status_code != 200:
            try:
                error = response.json().get("error") if len(response.content) <= 4096 else None
            except (ValueError, AttributeError):
                error = None
            if error in {"invalid_grant", "invalid_refresh_token", "token_expired",
                         "refresh_token_expired", "refresh_token_invalidated",
                         "refresh_token_reused", "invalid_client"}:
                store.write_locked(replace(session, state="REAUTH_REQUIRED", access_token="",
                                           refresh_token="", id_token=""))
                raise OAuthStop("SIWC_REAUTH_REQUIRED")
            raise OAuthStop("SIWC_REFRESH_RETRYABLE" if response.status_code >= 500
                            else "SIWC_REFRESH_REJECTED")
        token = _bounded_json(response, 100_000)
        try:
            jwks_uri, issuer = _discovery(client)
            subject = _verify_identity(client, jwks_uri, token.get("id_token"),
                                       session.client_id, None, issuer)
            if subject != session.subject:
                raise OAuthStop("SIWC_REFRESH_ACCOUNT_MISMATCH")
            replacement = session_from_exchange(store.registration, subject, token, now=now)
            verify_access_token(client, jwks_uri, replacement.access_token,
                                store.registration, subject, frozenset(replacement.scopes))
        except (TypeError, ValueError):
            raise OAuthStop("SIWC_REFRESH_RESPONSE_INVALID") from None
        store.write_locked(replacement)
        return _grant(replacement)


def disconnect(store: SessionStore, client: object) -> str:
    """Attempt documented revocation, then clear local credentials even on failure."""
    import httpx
    from hermes.app.llm.siwc_local_oauth import _bounded_json

    with store.locked():
        session = store.read_locked()
        if session is None:
            return "DISCONNECTED"
        confirmed = False
        if session.refresh_token:
            try:
                discovery = _bounded_json(client.get(AUTH_ORIGIN + "/.well-known/openid-configuration"), 100_000)
                endpoint = discovery.get("revocation_endpoint")
                if isinstance(endpoint, str) and endpoint.startswith(AUTH_ORIGIN + "/"):
                    response = client.post(endpoint, data={"token": session.refresh_token,
                                                           "token_type_hint": "refresh_token",
                                                           "client_id": session.client_id})
                    confirmed = response.status_code == 200
            except (httpx.TransportError, OAuthStop):
                pass
        store.remove_locked()
        return "DISCONNECTED" if confirmed else "DISCONNECTED_REMOTE_REVOCATION_UNCONFIRMED"
