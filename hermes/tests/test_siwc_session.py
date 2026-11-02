"""Offline-only persistent SIWC session tests. No real credential or socket."""

from __future__ import annotations

import json
import io
import os
import subprocess
import tempfile
import threading
import time
import unittest
from dataclasses import replace
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from hermes.app.llm.siwc_local_oauth import OAuthStop, Registration
from hermes.app.llm.siwc_session import (SessionStore, acquire_grant, disconnect,
                                          session_from_exchange)


SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"


class SessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name) / ".config/medvision-siwc-p1b"
        self.base.mkdir(parents=True, mode=0o700)
        os.chmod(self.base, 0o700)
        self.registration = Registration("urn:uuid:00000000-0000-0000-0000-000000000001",
                                         "oaiapp_synthetic")
        self.store = SessionStore(self.registration, self.base)
        self.private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(self.private.public_key()))
        public["kid"] = "synthetic-key"
        self.jwks = {"keys": [public]}

    def id_token(self, subject: str = "synthetic-subject", nonce: str | None = None) -> str:
        claims = {"iss": "https://auth.openai.com", "aud": self.registration.client_id,
                  "sub": subject, "exp": int(time.time()) + 3600}
        if nonce is not None:
            claims["nonce"] = nonce
        return jwt.encode(claims,
                          self.private, algorithm="RS256", headers={"kid": "synthetic-key"})

    def access_token(self, marker: str, subject: str = "synthetic-subject") -> str:
        return jwt.encode({"iss": "https://auth.openai.com", "aud": "https://api.openai.com/v1",
                           "sub": subject, "client_id": self.registration.client_id,
                           "scope": SCOPES, "jti": marker, "exp": int(time.time()) + 3600},
                          self.private, algorithm="RS256", headers={"kid": "synthetic-key"})

    def exchange(self, access="SYNTHETIC_ACCESS_1", refresh="SYNTHETIC_REFRESH_1") -> dict:
        return {"token_type": "Bearer", "scope": SCOPES, "expires_in": 3600,
                "access_token": self.access_token(access), "refresh_token": refresh,
                "id_token": self.id_token(), "earliest_refresh_at": time.time() - 1}

    def save(self, *, expired=False) -> None:
        session = session_from_exchange(self.registration, "synthetic-subject", self.exchange())
        if expired:
            session = replace(session, access_expires_at=time.time() - 1)
        with self.store.locked():
            self.store.write_locked(session)

    def client(self, handler):
        return httpx.Client(transport=httpx.MockTransport(handler), trust_env=False)

    def refresh_handler(self, requests: list[httpx.Request], *, error=None, wrong_subject=False):
        def handler(request):
            requests.append(request)
            if request.url.path.endswith("/.well-known/openid-configuration"):
                return httpx.Response(200, json={
                    "issuer": "https://auth.openai.com",
                    "authorization_endpoint": "https://auth.openai.com/api/accounts/authorize",
                    "token_endpoint": "https://auth.openai.com/api/accounts/oauth/token",
                    "jwks_uri": "https://auth.openai.com/.well-known/jwks.json"})
            if request.url.path.endswith("/.well-known/jwks.json"):
                return httpx.Response(200, json=self.jwks)
            if request.url.path.endswith("/oauth/token"):
                if error:
                    return httpx.Response(400, json={"error": error})
                token = self.exchange("SYNTHETIC_ACCESS_2", "SYNTHETIC_REFRESH_2")
                if wrong_subject:
                    token["id_token"] = self.id_token("other-subject")
                return httpx.Response(200, json=token)
            raise AssertionError("unexpected request")
        return handler

    def test_valid_saved_session_survives_restart_without_network(self):
        self.save()
        requests = []
        with self.client(lambda request: requests.append(request)) as client:
            grant = acquire_grant(SessionStore(self.registration, self.base), client)
        with self.store.locked():
            self.assertEqual(grant.bearer, self.store.read_locked().access_token)
        self.assertEqual(requests, [])
        self.assertEqual(self.store.status(), "CONNECTED")
        self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)

    def test_expired_session_rotates_once_and_second_client_reuses(self):
        self.save(expired=True)
        requests = []
        with self.client(self.refresh_handler(requests)) as client:
            first = acquire_grant(self.store, client)
            second = acquire_grant(self.store, client)
        self.assertEqual(first.bearer, second.bearer)
        self.assertEqual(sum(request.url.path.endswith("/oauth/token") for request in requests), 1)
        with self.store.locked():
            self.assertEqual(self.store.read_locked().refresh_token, "SYNTHETIC_REFRESH_2")

    def test_concurrent_clients_rotate_once(self):
        self.save(expired=True)
        requests = []
        results = []
        errors = []
        barrier = threading.Barrier(2)

        def run():
            try:
                barrier.wait(timeout=3)
                with self.client(self.refresh_handler(requests)) as client:
                    results.append(acquire_grant(self.store, client).bearer)
            except Exception as error:
                errors.append(error)

        threads = [threading.Thread(target=run) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
        self.assertEqual(errors, [])
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0], results[1])
        self.assertEqual(sum(request.url.path.endswith("/oauth/token") for request in requests), 1)

    def test_missing_offline_scope_or_refresh_never_persists(self):
        for field, value in (("scope", SCOPES.replace("offline_access", "")),
                             ("refresh_token", "")):
            token = self.exchange()
            token[field] = value
            with self.subTest(field=field), self.assertRaises(OAuthStop):
                session_from_exchange(self.registration, "synthetic-subject", token)
        self.assertFalse(self.store.path.exists())

    def test_invalid_grant_requires_reauth_and_clears_tokens(self):
        self.save(expired=True)
        requests = []
        with self.client(self.refresh_handler(requests, error="invalid_grant")) as client:
            with self.assertRaisesRegex(OAuthStop, "SIWC_REAUTH_REQUIRED"):
                acquire_grant(self.store, client)
        self.assertEqual(self.store.status(), "REAUTH_REQUIRED")
        with self.store.locked():
            self.assertEqual(self.store.read_locked().refresh_token, "")

    def test_wrong_subject_and_transient_error_preserve_old_record(self):
        self.save(expired=True)
        original = self.store.path.read_bytes()
        with self.client(self.refresh_handler([], wrong_subject=True)) as client:
            with self.assertRaises(OAuthStop):
                acquire_grant(self.store, client)
        self.assertEqual(self.store.path.read_bytes(), original)
        with self.client(lambda request: (_ for _ in ()).throw(httpx.ConnectError("offline"))) as client:
            with self.assertRaisesRegex(OAuthStop, "SIWC_REFRESH_NETWORK_RETRYABLE"):
                acquire_grant(self.store, client)
        self.assertEqual(self.store.path.read_bytes(), original)

    def test_unsafe_modes_and_symlink_fail_closed(self):
        self.save()
        os.chmod(self.store.path, 0o644)
        with self.assertRaisesRegex(OAuthStop, "SIWC_SESSION_FILE_UNSAFE"):
            self.store.status()
        os.chmod(self.store.path, 0o600)
        self.store.path.unlink()
        self.store.path.symlink_to(self.base / "missing")
        with self.assertRaisesRegex(OAuthStop, "SIWC_SESSION_FILE_UNSAFE"):
            self.store.status()

    def test_interrupted_atomic_save_preserves_previous_session(self):
        self.save()
        previous = self.store.path.read_bytes()
        with self.store.locked():
            updated = replace(self.store.read_locked(), refresh_token="SYNTHETIC_REFRESH_2")
            with patch("hermes.app.llm.siwc_session.os.replace", side_effect=OSError("interrupted")):
                with self.assertRaises(OSError):
                    self.store.write_locked(updated)
        self.assertEqual(self.store.path.read_bytes(), previous)
        self.assertFalse(list(self.base.glob(".session-*")))

    def test_disconnect_revokes_and_clears_local_file(self):
        self.save()
        requests = []
        def handler(request):
            requests.append(request)
            if request.method == "GET":
                return httpx.Response(200, json={"revocation_endpoint":
                                      "https://auth.openai.com/api/accounts/oauth/revoke"})
            return httpx.Response(200)
        with self.client(handler) as client:
            self.assertEqual(disconnect(self.store, client), "DISCONNECTED")
        self.assertEqual(len(requests), 2)
        self.assertFalse(self.store.path.exists())

    def test_auth_status_cli_is_offline_and_redacted(self):
        identity = {"version": 1, "ext_agent_host_id": self.registration.host_id,
                    "registration": {"client_id": self.registration.client_id,
                                     "state": "VERIFIED_THIS_SESSION"}}
        path = self.base / "identity.json"
        path.write_text(json.dumps(identity))
        os.chmod(path, 0o600)
        env = {"HOME": self.temp.name, "PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"}
        result = subprocess.run([str(Path(__file__).resolve().parents[2] / "scripts/hermes-local.sh"),
                                 "auth", "status"], env=env, capture_output=True, text=True,
                                timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["code"], "DISCONNECTED")
        self.assertNotIn(self.registration.client_id, result.stdout)
        self.assertFalse((self.base / "session.lock").exists())

    def test_live_parent_saved_session_skips_open_but_still_requires_run(self):
        from hermes.app import local_runtime
        self.save()
        terminal = io.StringIO()
        terminal.isatty = lambda: True
        output = io.StringIO()
        with (patch.object(local_runtime, "_readiness"),
              patch.object(local_runtime, "_prepare_copy", side_effect=lambda path: path),
              patch.object(local_runtime, "_create_synthetic_fixture", side_effect=lambda path: path),
              patch("hermes.app.llm.siwc_local_oauth.load_registration", return_value=self.registration),
              patch("hermes.app.llm.siwc_session.SessionStore", return_value=self.store),
              patch("hermes.app.llm.siwc_local_oauth.verify_model_catalog",
                    side_effect=lambda client, bearer, progress: progress.update(model_catalog_gets=1)),
              patch.object(local_runtime.sys, "stdin", terminal),
              patch("builtins.input", return_value="NO") as ask,
              redirect_stdout(output)):
            code, summary = local_runtime._run_live_parent()
        self.assertEqual(code, 3)
        self.assertEqual(summary["code"], "LIVE_NOT_RUN_OWNER_RUN_REQUIRED")
        self.assertEqual(summary["oauth_authorize_attempts"], 0)
        self.assertEqual(summary["model_catalog_gets"], 1)
        self.assertEqual(ask.call_count, 1)
        self.assertIn("WAITING_FOR_RUN", output.getvalue())
        self.assertNotIn("WAITING_FOR_OPEN", output.getvalue())
        self.assertNotIn("SYNTHETIC_REFRESH_1", output.getvalue())

    def test_returning_auth_rejects_different_account_without_overwrite(self):
        from hermes.app.llm.siwc_local_oauth import authorize_persistent
        self.save()
        before = self.store.path.read_bytes()
        token = self.exchange()
        token["id_token"] = self.id_token("other-subject", "fresh-nonce")
        token["access_token"] = self.access_token("new", "other-subject")
        def handler(request):
            if request.url.path.endswith("/.well-known/openid-configuration"):
                return httpx.Response(200, json={
                    "issuer": "https://auth.openai.com",
                    "authorization_endpoint": "https://auth.openai.com/api/accounts/authorize",
                    "token_endpoint": "https://auth.openai.com/api/accounts/oauth/token",
                    "jwks_uri": "https://auth.openai.com/.well-known/jwks.json"})
            if request.url.path.endswith("/.well-known/jwks.json"):
                return httpx.Response(200, json=self.jwks)
            if request.url.path.endswith("/oauth/token"):
                return httpx.Response(200, json=token)
            raise AssertionError("unexpected request")
        client = self.client(handler)
        with patch("httpx.Client", return_value=client), \
             patch("hermes.app.llm.siwc_local_oauth._callback_once",
                   return_value=("synthetic-code", "verifier", "http://127.0.0.1:1/auth/callback",
                                 "fresh-nonce")) as callback:
            with self.assertRaisesRegex(OAuthStop, "SIWC_ACCOUNT_MISMATCH"):
                authorize_persistent(self.registration, self.store)
        self.assertEqual(callback.call_args.args[3], self.store.read_locked().id_token)
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_first_persistent_connect_saves_verified_grant_for_restart(self):
        from hermes.app.llm.siwc_local_oauth import authorize_persistent
        token = self.exchange()
        token["id_token"] = self.id_token(nonce="fresh-nonce")
        def handler(request):
            if request.url.path.endswith("/.well-known/openid-configuration"):
                return httpx.Response(200, json={
                    "issuer": "https://auth.openai.com",
                    "authorization_endpoint": "https://auth.openai.com/api/accounts/authorize",
                    "token_endpoint": "https://auth.openai.com/api/accounts/oauth/token",
                    "jwks_uri": "https://auth.openai.com/.well-known/jwks.json"})
            if request.url.path.endswith("/.well-known/jwks.json"):
                return httpx.Response(200, json=self.jwks)
            if request.url.path.endswith("/oauth/token"):
                return httpx.Response(200, json=token)
            if request.url.path.endswith("/models"):
                return httpx.Response(200, json={"models": [{"slug": "gpt-6.1-sol",
                                                              "visibility": "list"}]})
            raise AssertionError("unexpected request")
        client = self.client(handler)
        with patch("httpx.Client", return_value=client), \
             patch("hermes.app.llm.siwc_local_oauth._callback_once",
                   return_value=("synthetic-code", "verifier", "http://127.0.0.1:1/auth/callback",
                                 "fresh-nonce")):
            grant = authorize_persistent(self.registration, self.store)
        self.assertEqual(self.store.status(), "CONNECTED")
        self.assertEqual(grant.bearer, token["access_token"])
        with self.client(lambda request: (_ for _ in ()).throw(AssertionError("network forbidden"))) as offline:
            reused = acquire_grant(SessionStore(self.registration, self.base), offline)
        self.assertEqual(reused.bearer, token["access_token"])


if __name__ == "__main__":
    unittest.main()
