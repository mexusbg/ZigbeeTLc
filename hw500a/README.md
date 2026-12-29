# HW500A A002 installation guide

**Check the PCB before flashing.** This is experimental community firmware for the round PIR with a purple **HW500A A002** PCB dated **20230618** and a **Tuya ZTU** radio module. The tested stock unit identified as `TS0202`, manufacturer `_TZ3000_bsvqrxru`, hardware 1, application 70. Other sensors share these Zigbee identifiers. Stop if the hardware differs or you cannot verify it.

The final firmware reports **Tuya / HW500A-A002**, software **3001-0149** and application version **73**. It supports motion, battery voltage, a configurable detection LED, and clearing occupancy when the physical PIR signal falls.

## Choose the next file

| What the sensor runs now | Send only this file | Confirm after reboot |
|---|---|---|
| Verified stock Tuya board | [Small v0142 conversion · 127,618 bytes](firmware/1141-d3a3-88993001-HW500A-v0142.zigbee) | TS202PIR1-z · 3001-0142 |
| HW500A on 3001-0142 | [v0148 intermediate · 129,554 bytes](firmware/1141-02e1-01483001-HW500A.zigbee) | TS202PIR1-z · 3001-0148 |
| HW500A on 3001-0148 | [v0149 upgrade · 129,554 bytes](firmware/1141-02e1-01493001-HW500A.zigbee) | HW500A-A002 · 3001-0149 |
| HW500A on 3001-0149 | No firmware update needed | Install the [converter](zigbee2mqtt/hw500a-a002.cjs) if needed |

Use the [release ZIP](https://github.com/mexusbg/ZigbeeTLc/releases/tag/hw500a-v0149) or clone this fork. Individual GitHub file links open a preview. Choose **Download raw file** to get the binary. Run `sha256sum -c SHA256SUMS` from the directory containing [SHA256SUMS](SHA256SUMS) or use PowerShell `Get-FileHash -Algorithm SHA256` and compare the selected file. The raw `.bin` files are for [wired recovery](SWIRE.md) only.

## Before starting

* Record the IEEE address, current model, firmware and automation entity IDs. Verify a fresh motion event. Keep the device close to a reliable Zigbee parent with fresh batteries or stable USB power throughout each update.
* Know how to recover the device. Conversion may lose network membership. There is no stock rollback image in this release. For a route back to the original firmware, make a verified private SWire backup **before** converting.
* Work on one sensor at a time. Never add the stock conversion image to a shared OTA index. Its Tuya image type is used by other products. Avoid force, downgrade, broadcast and automatic updates.

## Install with Zigbee2MQTT

The tested setup used Zigbee2MQTT 2.14.4. Use a [per-device custom OTA request](https://www.zigbee2mqtt.io/guide/usage/ota_updates.html#per-request-custom-index-firmware). Keep the standard ZigbeeTLc definition available for v0142 and v0148.

1. Select the next file in the table. Use the per-device upload in clients that offer it, or use the MQTT instructions below. At the stock stage, have the request ready before powering the sensor on and send it as soon as the device announces itself. For later stages, a motion report can provide a wake window.
2. Wait for increasing progress, completion, reboot and a successful interview. Allow 10–30 minutes per image on a good link. Leave power connected even if progress pauses. If progress stays at zero, let the request finish or time out before troubleshooting.
3. Check endpoint 1, Basic cluster `genBasic`, attributes `modelId`, `swBuildId` and `appVersion` using a fresh read. Re-interview the same IEEE address if the dashboard still shows the old model. A successful transfer alone does not confirm a successful boot. Stop if the device will not answer.
4. Repeat for the next row. **Install the converter before the v0149 reboot.** The stock conversion header version `0x88993001` is only an envelope. The converted client uses OTA manufacturer `0x1141`, image type `0x02E1` and file versions `0x01483001` and `0x01493001` for the two upgrades.
5. After v0149, check a motion event, a clear event and LED readback. Confirm your Home Assistant automations still reference the intended devices.

### Sending one file over MQTT

From this directory run the following command after replacing the address with your sensor's IEEE address and selecting its **current** stage. The helper validates the chosen image and creates a local payload. It has no network access and sends nothing.

```sh
python3 ota_payload.py --ieee 0x0123456789abcdef --from-stage stock > request.json
```

Use `stock`, `0142` or `0148` as appropriate. Publish the contents of the resulting file **once, without retain**, to `zigbee2mqtt/bridge/request/device/ota_update/update` using your authenticated MQTT client. Subscribe to `zigbee2mqtt/bridge/response/device/ota_update/update` and the sensor's state topic before sending. Adjust the base topic if necessary. The file contains your device address. Keep it private and recreate it for each stage.

### If the device goes quiet

On the tested stock unit a larger first image stalled at 0%. The smaller v0142 image transferred on battery power. Both image size and power source changed, so the cause is uncertain. Direct stock → v0149 and v0142 → v0149 upgrades have not been tested.

After conversion or the intermediate update, try a short coordinator-only pairing window if the device has left the network. Hold the button about eight seconds and release. v0142 has no LED feedback. Avoid a 15-second hold, which resets application settings. Move closer to the coordinator if needed. If you allow joining via routers, monitor for other devices and close pairing immediately afterwards. Verify the original address. Never repeat the stock conversion just because a cached screen still says TS0202.

## Zigbee2MQTT controls

Install **only** [hw500a-a002.cjs](zigbee2mqtt/hw500a-a002.cjs) under `external_converters` next to your Zigbee2MQTT configuration. Keep the test file outside the loader directory. Follow the [external converter guide](https://www.zigbee2mqtt.io/advanced/more/external_converters.html). Loading external JavaScript allows code execution. Restrict write access to converter and extension management topics and protect the frontend before enabling `advanced.enable_external_js`. Restart Zigbee2MQTT. The converter matches the new Tuya HW500A-A002 model and inherits the ZigbeeTLc PIR definition. It does not claim generic TS0202 devices.

| Control | Behavior |
|---|---|
| Occupancy | Use this for motion automations. Immediate clear follows the hardware falling edge. A pulse can last about 35 seconds or longer with movement. |
| Motion LED | Enables the detection flash. Button feedback stays available. A sleeping sensor may take time to confirm a change. |
| State / Action | State enables on/off commands to bound devices. Action can be empty when State is off. Button presses are handled locally. |
| PIR timeout | A minimum hold in timed mode. The default immediate-clear mode ignores this field. |
| Voltage / Battery | v0142 reads the regulated rail. v0148 and v0149 use the battery path and report voltage in 100 mV steps. USB-range readings show 3.3 V and 100%. Very fresh cells can look similar. |

On the final firmware, double-tap about half a second apart for a three-minute fast polling window when joined. Three flashes confirm it. The two tested v0148 → v0149 transfers started from normal reports without a button press or re-pairing.

## Validation and source

One board was recovered over SWire and a second matching board completed the staged stock conversion. Both returned fresh Basic reads for v0149. The portable converter was tested with simulated devices against the installed Zigbee2MQTT libraries. The live installation used a local address-restricted variant. Hardware revisions and other coordinators remain untested.

See [Build and test](BUILD.md) and [SWire recovery](SWIRE.md). Based on [pvvx/ZigbeeTLc](https://github.com/pvvx/ZigbeeTLc/tree/ff6512ea6352a844216226e95f69f4870b9d87e0). See [upstream license](LICENSE-ZigbeeTLc.txt) and [Apache 2.0](LICENSE-Apache-2.0.txt) for the applicable source notices.
