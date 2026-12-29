# SWire recovery for a Tuya ZTU

Use this guide if the sensor cannot boot or rejoin after an update. First rule out flat batteries, a sleeping device and a cached interview. Try [normal rejoining](README.md#if-the-device-goes-quiet) before opening the unit.

The identification and backup steps apply to compatible Telink modules with a verified SWire interface. **The pin numbers here apply to the ZTU only. The flash addresses and supplied images apply only to the tested HW500A A002 layout.** Never use the firmware on another board solely because the module matches.

## 1. Identify and isolate

Disconnect USB, batteries, bench power and other adapters before soldering or checking continuity. Photograph the module orientation. The tested board required a detached module for reliable communication. In-circuit programming may fail if the board loads the signal. Avoid removing the module unless equipped for PCB rework.

Use a programmer with Telink single-wire SWS support, flash readback and range-limited erasing. Examples include a compatible Telink programmer or a supported [TLSRPGM](https://github.com/pvvx/TLSRPGM) adapter. Check the programmer documentation for its own pinout. Connecting a UART to B1/B7 does not provide SWire.

## 2. Wire the module

With the antenna at the top and the **printed underside** facing you, SWS is fourth down the right and RST fourth down the left. VCC and GND are first and second from the left on the bottom edge. The **metal shield side** is mirrored. On that side VCC is at the far right. Confirm the printed names against the [Tuya ZTU pin table](https://developer.tuya.com/en/docs/iot/ztu-module-datasheet?id=Ka45nl4ywgabp).

| ZTU pad | Connection |
|---|---|
| 13 GND | Common ground with programmer and supply |
| 14 VCC | One regulated 3.3 V source with enough current for the module |
| 4 SWS | Programmer's 3.3 V bidirectional SWire data line |
| 18 RST | Active-low reset if supported by the programmer |

Use short leads. Do not apply 5 V or power the module from a GPIO. Do not connect a second supply. Check for bridges between pads while unpowered. Stop if current remains excessive or the module heats up.

## 3. Probe and save a private backup

1. Read the chip and flash identification. Use reset-assisted connection if the application sleeps immediately. Try a slower supported SWire speed. The detached test unit answered at 100 kbit/s with reset assistance. An electrical echo alone proves nothing about the target.
2. Confirm capacity. The tested module had 1 MiB. Read the **entire** flash twice to separate files. Compare the dumps byte for byte and save their hashes. Stop if the results differ. Keep both private. They may contain network keys, calibration and device identity. A dump taken after a failed conversion may already contain the wrong application.
3. Example read-only commands for a compatible TLSRPGM setup follow. Replace the port and use the read length only after confirming the capacity. Check the installed tool's help first. These examples use the [TLSRPGM command syntax](https://github.com/pvvx/TLSRPGM#tlsrpgm). The actual bench recovery used a separate ESP32-C3 programmer.

```sh
python3 TlsrPgm.py -pCOM3 i
python3 TlsrPgm.py -pCOM3 rf 0 0x100000 backup-a.bin
python3 TlsrPgm.py -pCOM3 rf 0 0x100000 backup-b.bin
cmp backup-a.bin backup-b.bin
sha256sum backup-a.bin backup-b.bin
```

## 4. Restore the HW500A application

Use the [raw v0142 application](firmware/HW500A_v0142.bin) to repeat the tested recovery. The [v0149 raw application](firmware/HW500A_v0149.bin) is also supplied for experienced users with a verified layout. The live v0149 tests used OTA. Verify [SHA256SUMS](SHA256SUMS). A Zigbee OTA container includes a header and cannot be written directly as a raw application.

* Confirm that the bootable application is at `0x000000–0x01FFFF` inclusive. Stop if the boot layout differs. Preserve all bytes from `0x020000` onward. Do not erase the entire flash or copy a dump from another module.
* The tested procedure erased only those 32 sectors of 4096 bytes. It wrote the raw application from offset `0x100` at address `0x100`, verified that data, then wrote the first 256 bytes at address zero last. Use a tool that can write without a second sector erase. Re-erasing sector zero for that final page would destroy the following data.
* Read back the full 128 KiB region and compare it with the original raw file padded to 128 KiB with `0xFF`. Compare the remainder with the pre-write backup. Stop on any difference.

Release reset, disconnect all power and remove the programmer before reassembly. Check orientation and shorts. Power from a single source. Pair if necessary and verify the original identity, running build and motion. For a v0142 recovery, continue with [the v0148 intermediate upgrade](README.md#choose-the-next-file).
