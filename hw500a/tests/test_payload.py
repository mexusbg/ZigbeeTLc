"""Offline tests for the per-device MQTT request generator."""
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = "0x0123456789abcdef"


def generate(stage, address=SAMPLE):
    return subprocess.run([sys.executable, "-B", str(ROOT / "ota_payload.py"),
                           "--ieee", address, "--from-stage", stage],
                          text=True, capture_output=True)


class PayloadTest(unittest.TestCase):
    def test_correct_images(self):
        names = {"stock": "1141-d3a3-88993001-HW500A-v0142.zigbee",
                 "0142": "1141-02e1-01483001-HW500A.zigbee",
                 "0148": "1141-02e1-01493001-HW500A.zigbee"}
        for stage, name in names.items():
            with self.subTest(stage=stage):
                result = generate(stage)
                self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual(data["id"], SAMPLE)
                self.assertEqual(data["hex"]["file_name"], name)
                self.assertEqual(bytes.fromhex(data["hex"]["data"]),
                                 (ROOT / "firmware" / name).read_bytes())

    def test_reject_invalid_targets(self):
        for stage, addr in [("0149", SAMPLE), ("stock", "all"), ("0142", "0x0000000000000000"),
                            ("0148", "0xffffffffffffffff")]:
            result = generate(stage, addr)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_integrity(self):
        for line in (ROOT / "SHA256SUMS").read_text().splitlines():
            digest, name = line.split()
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
