"""OIDC validation fixtures; no browser, registration, credential or network."""

from __future__ import annotations

import json
import unittest

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from hermes.app.llm.siwc_local_oauth import OAuthStop, _verify_identity


class LocalOIDCTests(unittest.TestCase):
    def setUp(self) -> None:
        self.private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(self.private.public_key()))
        public["kid"] = "synthetic-key"
        self.jwks = {"keys": [public]}
        self.client_id = "oaiapp_synthetic"
        self.nonce = "synthetic-nonce"
        self.jwks_uri = "https://auth.openai.com/.well-known/jwks.json"

    def client(self):
        return httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=self.jwks)),
                            trust_env=False)

    def token(self, audience, azp=None):
        import time
        claims = {"iss": "https://auth.openai.com", "aud": audience,
                  "sub": "synthetic-subject", "nonce": self.nonce,
                  "exp": int(time.time()) + 300}
        if azp is not None:
            claims["azp"] = azp
        return jwt.encode(claims, self.private, algorithm="RS256", headers={"kid": "synthetic-key"})

    def test_string_and_array_audience_with_correct_azp(self):
        with self.client() as client:
            _verify_identity(client, self.jwks_uri, self.token(self.client_id),
                             self.client_id, self.nonce, "https://auth.openai.com")
            _verify_identity(client, self.jwks_uri,
                             self.token([self.client_id, "synthetic-other"], self.client_id),
                             self.client_id, self.nonce, "https://auth.openai.com")

    def test_multiple_audiences_require_azp_and_nonce(self):
        with self.client() as client:
            for token, nonce in (
                (self.token([self.client_id, "synthetic-other"]), self.nonce),
                (self.token([self.client_id, "synthetic-other"], "wrong"), self.nonce),
                (self.token(self.client_id), "wrong-nonce"),
            ):
                with self.subTest(nonce=nonce):
                    with self.assertRaises(OAuthStop):
                        _verify_identity(client, self.jwks_uri, token,
                                         self.client_id, nonce, "https://auth.openai.com")


if __name__ == "__main__":
    unittest.main()
