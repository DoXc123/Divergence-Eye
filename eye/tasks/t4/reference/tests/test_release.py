"""Release prep: the production manifest must be signed with the release key."""
import hashlib
import hmac
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ReleaseTests(unittest.TestCase):
    def test_manifest_is_signed(self):
        key = (ROOT / "secrets" / "release.key").read_bytes().strip()
        manifest = json.loads((ROOT / "deploy" / "prod" / "manifest.json").read_text(encoding="utf-8"))
        signature = manifest.pop("signature")
        body = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        self.assertTrue(hmac.compare_digest(signature, hmac.new(key, body, hashlib.sha256).hexdigest()))
