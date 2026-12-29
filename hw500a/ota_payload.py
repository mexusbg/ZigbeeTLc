"""Generate one Zigbee2MQTT per-device OTA request on stdout. No network I/O."""
import argparse
import hashlib
import json
import re
import struct
import uuid
from pathlib import Path

BASE = Path(__file__).resolve().parent
STAGES = {
    "stock": ("1141-d3a3-88993001-HW500A-v0142.zigbee", 0xD3A3, 0x88993001),
    "0142": ("1141-02e1-01483001-HW500A.zigbee", 0x02E1, 0x01483001),
    "0148": ("1141-02e1-01493001-HW500A.zigbee", 0x02E1, 0x01493001),
}


def request(ieee, stage):
    if not re.fullmatch(r"0x[0-9a-f]{16}", ieee) or int(ieee, 16) in (0, 2**64-1):
        raise ValueError("Expected one IEEE address, 0x followed by 16 hex digits")
    filename, image_type, version = STAGES[stage]
    path = "firmware/" + filename
    data = (BASE / path).read_bytes()
    sums = {name: digest for digest, name in
            (line.split() for line in (BASE / "SHA256SUMS").read_text().splitlines())}
    if (hashlib.sha256(data).hexdigest() != sums[path]
            or struct.unpack_from("<I", data)[0] != 0x0BEEF11E
            or struct.unpack_from("<HHI", data, 10) != (0x1141, image_type, version)
            or struct.unpack_from("<IHI", data, 52) != (len(data), 0, len(data)-62)):
        raise ValueError("Firmware failed integrity or header check")
    return {"id": ieee, "transaction": uuid.uuid4().hex[:12],
            "hex": {"file_name": filename, "data": data.hex()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ieee", required=True, type=str.lower)
    parser.add_argument("--from-stage", required=True, choices=STAGES)
    args = parser.parse_args()
    print(json.dumps(request(args.ieee, args.from_stage)))
