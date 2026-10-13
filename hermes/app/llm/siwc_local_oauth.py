"""One returning SIWC sign-in for the local synthetic Hermes runner.

Only the existing host/client registration is read. Tokens remain in memory.
This module is never imported by the offline doctor or offline turn.
"""

from __future__ import annotations

import base64
import ctypes
import hashlib
import json
import os
import secrets
import stat
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from hermes.app.llm.siwc import AccessGrant, PINNED_MODEL, PUBLIC_BASE_URL


AUTH_ORIGIN = "https://auth.openai.com"
AUTHORIZE = AUTH_ORIGIN + "/api/accounts/authorize"
TOKEN = AUTH_ORIGIN + "/api/accounts/oauth/token"
RESOURCE = PUBLIC_BASE_URL
SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"


class OAuthStop(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class Registration:
    host_id: str
    client_id: str


def _open_private_url(url: str) -> None:
    """Use macOS LaunchServices, keeping id_token_hint out of process argv."""
    try:
        core = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        launch = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
        core.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
        core.CFStringCreateWithCString.restype = ctypes.c_void_p
        core.CFURLCreateWithString.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        core.CFURLCreateWithString.restype = ctypes.c_void_p
        core.CFRelease.argtypes = [ctypes.c_void_p]
        launch.LSOpenCFURLRef.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        launch.LSOpenCFURLRef.restype = ctypes.c_int32
        value = core.CFStringCreateWithCString(None, url.encode("utf-8"), 0x08000100)
        if not value:
            raise ValueError
        try:
            target = core.CFURLCreateWithString(None, value, None)
            if not target:
                raise ValueError
            try:
                if launch.LSOpenCFURLRef(target, None) != 0:
                    raise ValueError
            finally:
                core.CFRelease(target)
        finally:
            core.CFRelease(value)
    except (OSError, ValueError, AttributeError):
        raise OAuthStop("SIWC_BROWSER_OPEN_FAILED") from None


def load_registration(path: Path | None = None) -> Registration:
    """Read only two nonsecret IDs, rejecting symlinks, races and loose modes."""
    path = path or Path.home() / ".config/medvision-siwc-p1b/identity.json"
    parent = path.parent
    directory = os.lstat(parent)
    if not stat.S_ISDIR(directory.st_mode) or directory.st_uid != os.getuid() or stat.S_IMODE(directory.st_mode) != 0o700:
        raise OAuthStop("SIWC_REGISTRATION_DIR_UNSAFE")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        metadata = os.fstat(descriptor)
        if (not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid()
                or stat.S_IMODE(metadata.st_mode) != 0o600 or metadata.st_size > 4096):
            raise OAuthStop("SIWC_REGISTRATION_FILE_UNSAFE")
        raw = os.read(descriptor, 4097)
    finally:
        os.close(descriptor)
    try:
        value = json.loads(raw)
        if (set(value) != {"version", "ext_agent_host_id", "registration"}
                or value["version"] != 1
                or set(value["registration"]) != {"client_id", "state"}
                or value["registration"]["state"] != "VERIFIED_THIS_SESSION"):
            raise ValueError
        host_id = value["ext_agent_host_id"]
        client_id = value["registration"]["client_id"]
        if (not isinstance(host_id, str) or not host_id.startswith("urn:uuid:")
                or not isinstance(client_id, str) or not client_id.startswith("oaiapp_")
                or len(host_id) > 100 or len(client_id) > 200):
            raise ValueError
    except (TypeError, KeyError, ValueError):
        raise OAuthStop("SIWC_REGISTRATION_SCHEMA_INVALID") from None
    return Registration(host_id, client_id)


def _bounded_json(response: object, limit: int = 1_000_000) -> dict:
    if len(response.content) > limit or response.status_code != 200:
        raise OAuthStop("SIWC_AUTH_HTTP_REJECTED")
    try:
        value = response.json()
    except ValueError:
        raise OAuthStop("SIWC_AUTH_JSON_INVALID") from None
    if not isinstance(value, dict):
        raise OAuthStop("SIWC_AUTH_JSON_INVALID")
    return value


def _discovery(client: object) -> tuple[str, str]:
    doc = _bounded_json(client.get(AUTH_ORIGIN + "/.well-known/openid-configuration"), 100_000)
    jwks = doc.get("jwks_uri")
    if (doc.get("issuer") != AUTH_ORIGIN or doc.get("authorization_endpoint") != AUTHORIZE
            or doc.get("token_endpoint") != TOKEN or not isinstance(jwks, str)
            or not jwks.startswith(AUTH_ORIGIN + "/") or urlsplit(jwks).query):
        raise OAuthStop("SIWC_OIDC_DISCOVERY_MISMATCH")
    return jwks, doc["issuer"]


def _callback_once(client_id: str, host_id: str, progress: dict[str, int],
                   id_token_hint: str | None = None) -> tuple[str, str, str, str]:
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    received: list[dict[str, list[str]]] = []

    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            return

        def do_GET(self) -> None:
            parsed = urlsplit(self.path)
            if parsed.path != "/auth/callback" or self.headers.get("Host") != f"127.0.0.1:{server.server_port}":
                self.send_error(404)
                return
            params = parse_qs(parsed.query, keep_blank_values=True)
            received.append(params)
            body = b"MedVision local sign-in received. Return to the terminal."
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = HTTPServer(("127.0.0.1", 0), Callback)
    server.timeout = 120
    callback = f"http://127.0.0.1:{server.server_port}/auth/callback"
    parameters = {
        "client_id": client_id, "ext_agent_host_id": host_id,
        "response_type": "code", "redirect_uri": callback, "scope": SCOPES,
        "resource": RESOURCE, "state": state, "nonce": nonce,
        "code_challenge_method": "S256", "code_challenge": challenge,
    }
    if id_token_hint:
        parameters["id_token_hint"] = id_token_hint
    query = urlencode(parameters)
    try:
        progress["oauth_authorize_attempts"] = 1
        _open_private_url(AUTHORIZE + "?" + query)
        server.handle_request()
    finally:
        server.server_close()
    if len(received) != 1:
        raise OAuthStop("SIWC_CALLBACK_TIMEOUT")
    values = received[0]
    if (any(len(v) != 1 for v in values.values()) or values.get("state") != [state]
            or values.get("client_id", [client_id]) != [client_id]
            or "error" in values or len(values.get("code", [])) != 1
            or not values["code"][0]):
        raise OAuthStop("SIWC_CALLBACK_REJECTED")
    return values["code"][0], verifier, callback, nonce


def _verify_identity(client: object, jwks_uri: str, token: str, client_id: str,
                     nonce: str | None, issuer: str) -> str:
    import jwt

    keys = _bounded_json(client.get(jwks_uri), 200_000).get("keys")
    if not isinstance(keys, list) or len(keys) > 32:
        raise OAuthStop("SIWC_JWKS_INVALID")
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str):
            raise ValueError
        matched = [key for key in keys if key.get("kid") == header["kid"]]
        if len(matched) != 1:
            raise ValueError
        public = jwt.PyJWK.from_dict(matched[0]).key
        claims = jwt.decode(token, public, algorithms=["RS256"],
                            audience=client_id, issuer=issuer,
                            options={"require": ["iss", "aud", "exp", "sub"] +
                                     (["nonce"] if nonce is not None else [])})
        audience = claims["aud"]
        if ((nonce is not None and claims.get("nonce") != nonce)
                or not isinstance(claims.get("sub"), str)
                or not claims["sub"] or
                (isinstance(audience, list) and len(audience) > 1 and claims.get("azp") != client_id)
                or ("azp" in claims and claims["azp"] != client_id)):
            raise ValueError
    except (jwt.PyJWTError, ValueError, TypeError, KeyError):
        raise OAuthStop("SIWC_ID_TOKEN_INVALID") from None
    return claims["sub"]


def verify_access_token(client: object, jwks_uri: str, token: str,
                        registration: Registration, subject: str,
                        granted: frozenset[str]) -> None:
    """Verify the saved bearer belongs to the selected issued client/account."""
    import jwt

    keys = _bounded_json(client.get(jwks_uri), 200_000).get("keys")
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != "RS256" or not isinstance(keys, list):
            raise ValueError
        matched = [key for key in keys if key.get("kid") == header.get("kid")]
        if len(matched) != 1:
            raise ValueError
        public = jwt.PyJWK.from_dict(matched[0]).key
        claims = jwt.decode(token, public, algorithms=["RS256"],
                            audience=RESOURCE, issuer=AUTH_ORIGIN,
                            options={"require": ["iss", "aud", "exp", "sub", "client_id", "scope"]})
        if (claims.get("sub") != subject or claims.get("client_id") != registration.client_id
                or not isinstance(claims.get("scope"), str)
                or not granted.issubset(set(claims["scope"].split()))):
            raise ValueError
    except (jwt.PyJWTError, ValueError, TypeError, KeyError):
        raise OAuthStop("SIWC_ACCESS_TOKEN_INVALID") from None


def verify_model_catalog(client: object, access: str, progress: dict[str, int]) -> None:
    progress["model_catalog_gets"] = 1
    catalog = _bounded_json(client.get(PUBLIC_BASE_URL + "/models",
                                     headers={"Authorization": "Bearer " + access}), 8_000_000)
    models = catalog.get("models")
    if (not isinstance(models, list) or not any(
            isinstance(model, dict) and model.get("slug") == PINNED_MODEL
            and model.get("visibility") == "list" for model in models)):
        raise OAuthStop("SIWC_MODEL_NOT_LISTED")


def authorize_once(registration: Registration, progress: dict[str, int] | None = None) -> AccessGrant:
    """One browser authorization and one token exchange, with no persistence."""
    import httpx

    progress = progress if progress is not None else {}

    with httpx.Client(transport=httpx.HTTPTransport(retries=0, trust_env=False),
                      trust_env=False, follow_redirects=False,
                      timeout=httpx.Timeout(10, connect=3)) as client:
        jwks_uri, issuer = _discovery(client)
        code, verifier, callback, nonce = _callback_once(registration.client_id, registration.host_id, progress)
        token = _bounded_json(client.post(TOKEN, data={
            "grant_type": "authorization_code", "client_id": registration.client_id,
            "code": code, "code_verifier": verifier, "redirect_uri": callback,
            "resource": RESOURCE,
        }), 100_000)
        access = token.get("access_token")
        identity = token.get("id_token")
        scopes = token.get("scope")
        lifespan = token.get("expires_in")
        if (token.get("token_type", "Bearer").lower() != "bearer"
                or not isinstance(access, str) or not isinstance(identity, str)
                or not isinstance(scopes, str) or not isinstance(lifespan, int)
                or lifespan <= 60 or lifespan > 86400):
            raise OAuthStop("SIWC_TOKEN_RESPONSE_INVALID")
        _verify_identity(client, jwks_uri, identity, registration.client_id, nonce, issuer)
        granted = frozenset(scopes.split())
        if not {"chatgpt.tokens.use.direct", "resource.invoke"}.issubset(granted):
            raise OAuthStop("SIWC_PLAN_SCOPE_MISSING")
        verify_model_catalog(client, access, progress)
        grant = AccessGrant(access, granted, PINNED_MODEL, PUBLIC_BASE_URL,
                            True, True, datetime.now(timezone.utc) + timedelta(seconds=lifespan - 30))
        grant.validate()
        return grant


def authorize_persistent(registration: Registration, store: object,
                         progress: dict[str, int] | None = None) -> AccessGrant:
    """Explicit returning sign-in; persist only after full identity/scope checks."""
    import httpx
    from hermes.app.llm.siwc_session import _grant, session_from_exchange

    progress = progress if progress is not None else {}
    with store.locked():
        previous = store.read_locked()
    hint = previous.id_token if previous and previous.state == "CONNECTED" else None
    with httpx.Client(transport=httpx.HTTPTransport(retries=0, trust_env=False),
                      trust_env=False, follow_redirects=False,
                      timeout=httpx.Timeout(10, connect=3)) as client:
        jwks_uri, issuer = _discovery(client)
        code, verifier, callback, nonce = _callback_once(registration.client_id,
                                                           registration.host_id, progress, hint)
        token = _bounded_json(client.post(TOKEN, data={
            "grant_type": "authorization_code", "client_id": registration.client_id,
            "code": code, "code_verifier": verifier, "redirect_uri": callback,
            "resource": RESOURCE,
        }), 100_000)
        subject = _verify_identity(client, jwks_uri, token.get("id_token"),
                                   registration.client_id, nonce, issuer)
        session = session_from_exchange(registration, subject, token)
        verify_access_token(client, jwks_uri, session.access_token, registration,
                            subject, frozenset(session.scopes))
        if previous is not None and previous.subject != subject:
            raise OAuthStop("SIWC_ACCOUNT_MISMATCH")
        verify_model_catalog(client, session.access_token, progress)
        with store.locked():
            current = store.read_locked()
            if (current is not None and (current.subject != subject
                    or current.client_id != session.client_id or current.host_id != session.host_id)):
                raise OAuthStop("SIWC_ACCOUNT_MISMATCH")
            if (current is None) != (previous is None) or (current is not None
                    and previous is not None and current.refresh_token != previous.refresh_token):
                raise OAuthStop("SIWC_SESSION_CHANGED")
            store.write_locked(session)
        return _grant(session)
