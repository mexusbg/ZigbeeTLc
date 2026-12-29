# Rebuilding the HW500A images

Use a full clone of this fork. The release ZIP contains the installation files. Source patches under `hw500a/patches` are independent diffs against [the pinned upstream tree](https://github.com/pvvx/ZigbeeTLc/commit/ff6512ea6352a844216226e95f69f4870b9d87e0). Each patch modifies the TS0202 PIR1 build target inside a temporary working directory. Applying all three patches in sequence would produce the wrong build.

The tested build environment used Ubuntu 22.04 on x86-64, Python 3, GNU Make, GCC for host tests, patch, tar, bzip2 and unzip. The parent project supplies the Telink SDK and TC32 compiler archives. Review the upstream toolchain before executing it. Use a clean Linux checkout with LF line endings and an executable temporary filesystem.

From the repository root run

```sh
python3 -B hw500a/build.py --out /tmp/hw500a-release-check
cd hw500a
sha256sum -c SHA256SUMS
python3 -B tests/test_payload.py
```

The output directory must be new. Omit `--out` for verification only. The script runs the host tests for v0148 and v0149, checks the application headers, size, CRC and OTA content, then compares every release binary with the checked-in bytes. The stock v0142 package uses a Tuya conversion header over the HW500A application.

The SDK linker reports three unresolved symbols in these builds and in the original reference build. They are `ss_apsmeSwitchKeyReq`, `ss_apsmeTransportKeyReq` and `tl_zbNwkBeaconPayloadUpdate`. Pairing, motion and OTA worked on the tested hardware. Network key changes were not tested.

For the converter test, use Node.js 24 and the Zigbee2MQTT dependency `zigbee-herdsman-converters@26.139.0` on the module search path. Run `node --test zigbee2mqtt/hw500a-a002.test.cjs` from this directory. The test uses simulated endpoints and no radio. Recheck the upstream ZigbeeTLc base definition after dependency updates.

## Board mapping

| ZTU signal | Function |
|---|---|
| PB4 | Active-high PIR input through R16 |
| PD2 | Active-low button |
| PD7 | Active-high motion LED driver |
| PC4 | Battery measurement path |
| PC5 | Regulated supply measurement |

The v0142 application keeps the LED off. v0148 adds LED control, separate battery measurement and immediate clearing. v0149 changes the advertised model and build identifiers while retaining the same board logic. Modified source files retain their upstream headers. See the [upstream license](LICENSE-ZigbeeTLc.txt) and [Apache 2.0](LICENSE-Apache-2.0.txt).
