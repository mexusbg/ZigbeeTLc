"""Rebuild the three HW500A A002 releases in an isolated Linux directory."""
import argparse
import hashlib
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def conversion(raw):
    # Stock Tuya OTA envelope. The application inside uses private type 0x02e1.
    return struct.pack("<I5HIH32sIHI", 0x0BEEF11E, 256, 56, 0, 0x1141, 0xD3A3,
                       0x88993001, 2, b"Tuya to ZigbeeTlc", len(raw)+62, 0, len(raw)) + raw


def run(work, *args):
    result = subprocess.run(args, cwd=work, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    if result.returncode:
        sys.exit(result.stdout[-3500:])
    for line in result.stdout.splitlines():
        if "warning" in line.lower() or "PASS" in line:
            print(line)


def build(work, release, output):
    # Each patch starts from the original upstream sources.
    src = work / "src"
    shutil.copytree(ROOT / "src", src, dirs_exist_ok=True)
    run(work, "patch", "-p1", "--batch", "--forward", "--fuzz=0",
        "-i", str(HERE / "patches" / (release+".patch")))
    if release != "0142":
        for test in ("test_cells.py", "test_motion.py"):
            run(work, sys.executable, "-B", str(HERE / "tests" / test), str(src))
    run(work, "make", "-s", "-j4", "VERSION_BIN=_v"+release, "OUT_PATH=./build-"+release,
        "PROJECT_NAME=HW500A", "POJECT_DEF=-DBOARD=BOARD_TS0202_PIR1",
        "ZNAME=Tuya:HW500A", "PYTHON=python3")
    name = f"HW500A_v{release}.bin"
    raw = (work / "bin" / name).read_bytes()
    ota_name = f"1141-02e1-{release}3001-HW500A.zigbee"
    ota = (work / "bin" / ota_name).read_bytes()
    version = int(release+"3001", 16)
    model = b"HW500A-A002" if release == "0149" else b"TS202PIR1-z"
    if not (len(raw) <= 0x20000 and raw[8:12] == b"KNLT" and model in raw
            and struct.unpack_from("<I", raw, 24)[0] == len(raw)
            and struct.unpack_from("<I", raw, 2)[0] == version
            and struct.unpack_from("<HH", raw, 18) == (0x1141, 0x02e1)
            and zlib.crc32(raw[:-4]) ^ 0xffffffff == int.from_bytes(raw[-4:], "little")
            and struct.unpack_from("<HHI", ota, 10) == (0x1141, 0x02e1, version)
            and ota[62:] == raw):
        sys.exit("Image verification failed for "+release)
    if release == "0142":
        ota_name = "1141-d3a3-88993001-HW500A-v0142.zigbee"
        ota = conversion(raw)
    artifacts = {ota_name: ota}
    if release != "0148":
        artifacts[name] = raw
    for filename, data in artifacts.items():
        if output:
            (output / filename).write_bytes(data)
        if data != (HERE / "firmware" / filename).read_bytes():
            sys.exit("Does not match the tested image: "+filename)
        print(hashlib.sha256(data).hexdigest(), filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Create this new output directory")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="hw500a-") as tmp:
        work = Path(tmp)
        for directory in ("tools", "make_z", "make_zb"):
            shutil.copytree(ROOT / directory, work / directory)
        shutil.copyfile(ROOT / "makefile", work / "makefile")
        (work / "bin").mkdir()
        run(work, "make", "install")
        for release in ("0142", "0148", "0149"):
            build(work, release, args.out)


if __name__ == "__main__":
    main()
