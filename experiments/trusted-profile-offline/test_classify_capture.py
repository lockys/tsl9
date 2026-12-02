import json
import unittest

from classify_capture import InvalidCapture, classify


def capture(*rows):
    header = {"schema": "tsl9-hardware-log-v1", "mode": "BLE", "reason": "stopped",
              "records": len(rows), "startedElapsedMs": 10, "includeCanData": False}
    return "\n".join(json.dumps(x) for x in (header, *rows))


def a0(**changes):
    row = {"elapsedMs": 1, "source": "hardware_rx", "kind": "device_info", "cmd": 160,
           "length": 18, "hwByte": 7, "bootByte": 50, "appByte": 65,
           "normalMode": True, "identity": "redacted"}
    row.update(changes)
    return row


class CaptureTests(unittest.TestCase):
    def test_observation_not_identity(self):
        auth = {"elapsedMs": 2, "source": "hardware_rx", "kind": "auth_status",
                "cmd": 168, "length": 1, "payload": "redacted"}
        result = classify(capture(a0(), auth))
        self.assertEqual(result["classification"], "a0_observed_unverified")
        self.assertEqual(result["a0_observations"][0]["appByte"], 65)
        self.assertEqual(result["redacted_auth_records"], 1)
        self.assertFalse(result["identity_verified"] or result["pairing_verified"] or result["permitted"])

    def test_missing_and_short(self):
        short = {"elapsedMs": 1, "source": "hardware_rx", "kind": "ble_reply",
                 "cmd": 160, "length": 17, "payload": "redacted"}
        self.assertEqual(classify(capture(short))["classification"], "no_a0_observed")

    def test_invalid(self):
        invalid = [capture(a0(length=17)), capture(a0(cmd=161)), capture(a0(hwByte=True)),
                   capture(a0(identity="claimed")), capture(a0(), a0(elapsedMs=0)),
                   capture(a0()).replace('"records": 1', '"records": 2'),
                   capture(a0()).replace('"cmd": 160', '"cmd": 160, "cmd": 160'),
                   capture(a0()).replace('"kind": "device_info"', '"kind": "ble_reply"'),
                   '{}', 'not json']
        for text in invalid:
            with self.subTest(text=text), self.assertRaises(InvalidCapture):
                classify(text)


if __name__ == "__main__":
    unittest.main()
