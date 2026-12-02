#!/usr/bin/env python3
"""Classify a local HardwareCapture JSONL export, never authenticate it."""
import argparse
import json
from pathlib import Path


class InvalidCapture(ValueError):
    pass


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidCapture("duplicate JSON key")
        result[key] = value
    return result


def _integer(value, minimum, maximum):
    return type(value) is int and minimum <= value <= maximum


def classify(text):
    try:
        lines = text.splitlines()
        if not lines or any(not line.strip() for line in lines):
            raise InvalidCapture("empty capture or blank line")
        rows = [json.loads(line, object_pairs_hook=_object) for line in lines]
        if any(type(row) is not dict for row in rows):
            raise InvalidCapture("JSON objects required")
        header, records = rows[0], rows[1:]
        if (header.get("schema") != "tsl9-hardware-log-v1"
                or header.get("mode") not in ("BLE", "CAN", "TEXT")
                or not _integer(header.get("records"), 0, 10000)
                or header["records"] != len(records)
                or not _integer(header.get("startedElapsedMs"), 0, 2**63 - 1)
                or type(header.get("includeCanData")) is not bool
                or not isinstance(header.get("reason"), str)):
            raise InvalidCapture("invalid header or record count")
        observed = []
        auth_count = 0
        last = -1
        for row in records:
            elapsed = row.get("elapsedMs")
            if (row.get("source") != "hardware_rx" or not isinstance(row.get("kind"), str)
                    or not _integer(elapsed, 0, 2**63 - 1) or elapsed < last):
                raise InvalidCapture("invalid record metadata")
            last = elapsed
            kind = row["kind"]
            if kind in ("device_info", "auth_status", "ble_reply", "can_status", "can_rx"):
                cmd, length = row.get("cmd"), row.get("length")
                if (header["mode"] == "TEXT" or not _integer(cmd, 0, 255)
                        or not _integer(length, 0, 2**31 - 1)):
                    raise InvalidCapture("invalid packet record")
                if kind == "device_info":
                    if (cmd != 0xa0 or length < 18 or row.get("identity") != "redacted"
                            or any(not _integer(row.get(k), 0, 255) for k in ("hwByte", "bootByte", "appByte"))
                            or type(row.get("normalMode")) is not bool):
                        raise InvalidCapture("invalid A0 record")
                    observed.append({k: row[k] for k in ("hwByte", "bootByte", "appByte", "normalMode")})
                elif kind == "auth_status":
                    if cmd != 0xa8 or row.get("payload") != "redacted":
                        raise InvalidCapture("invalid auth record")
                    auth_count += 1
                elif cmd == 0xa0 and length >= 18 or cmd == 0xa8:
                    raise InvalidCapture("packet kind inconsistent with command")
        return {"classification": "a0_observed_unverified" if observed else "no_a0_observed",
                "a0_observations": observed, "redacted_auth_records": auth_count,
                "identity_verified": False, "pairing_verified": False, "permitted": False}
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise InvalidCapture("invalid JSON") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    try:
        result = classify(args.capture.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, InvalidCapture) as exc:
        parser.exit(2, "Invalid capture: %s\n" % exc)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
