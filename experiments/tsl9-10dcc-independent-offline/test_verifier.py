"""Negative tests for the offline source and retained-listing integrity gates."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import verify


class VerifyTests(unittest.TestCase):
    def test_unmodified(self):
        with contextlib.redirect_stdout(io.StringIO()):
            verify.main()

    def test_mutated_and_truncated_image(self):
        image = verify.IMAGE.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'image.bin'
            for payload in (image[:-1], image[:0x10dcc-verify.BASE] + bytes([image[0x10dcc-verify.BASE] ^ 1]) + image[0x10dcc-verify.BASE+1:]):
                p.write_bytes(payload)
                with self.subTest(size=len(payload)), patch.object(verify, 'IMAGE', p):
                    with self.assertRaises(AssertionError):
                        verify.main()

    def test_altered_listing_rejected(self):
        evidence = json.loads(verify.EVIDENCE.read_text(encoding='utf8'))
        f = next(f for f in evidence['selected_functions'] if f['name'] == 'tsl9_registered_callbacks_provider_10dcc')
        f['operations'][0]['bytes'] = '00000000'
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'evidence.json'
            p.write_text(json.dumps(evidence), encoding='utf8')
            with patch.object(verify, 'EVIDENCE', p), self.assertRaises(AssertionError):
                verify.main()


if __name__ == '__main__':
    unittest.main()
