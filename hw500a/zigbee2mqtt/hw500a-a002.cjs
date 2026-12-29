"use strict";

// External converter for the converted HW500A A002 only. No fallback zigbeeModel.
const {Binary, access} = require("zigbee-herdsman-converters");
const {definitions} = require("zigbee-herdsman-converters/devices/zigbeetlc");
const modelID = "TS202PIR1-z";
const boardModel = "HW500A-A002";
const ieeeAddr = /^0x[0-9a-f]{16}$/i;
const cluster = "msOccupancySensing";
const led = 0x5109;
const attrs = [led, 0x5110, 0x5111, 0x5112, 0x5113, 0x5114, 0x5115, 0x5116, 0x5117, 0x5118, "pirOToUDelay"];
const base = definitions.find((definition) => definition.model === modelID);
if (!base?.extend || !base.ota) throw new Error("Review the installed ZigbeeTLc PIR definition before loading HW500A");

function decode(data) {
    const raw = data[led];
    if (![true, false, 1, 0].includes(raw)) return;
    const result = {motion_led: raw ? "ON" : "OFF"};
    // Keep the existing HA template and Read diagnostics button synchronized.
    // Do not replace the cached diagnostic snapshot on ordinary occupancy reports.
    if (attrs.every((key) => data[key] != null)) {
        result.hw500a = Object.fromEntries(attrs.map((key) => [key, data[key]]));
    }
    return result;
}

function checkEndpoint(entity) {
    if (entity.ID !== 1 || !ieeeAddr.test(entity.deviceIeeeAddress)) {
        throw new Error("Motion LED requires HW500A-A002 on endpoint 1");
    }
}

const motionLed = {
    isModernExtend: true,
    exposes: [
        new Binary("motion_led", access.ALL, "ON", "OFF")
            .withLabel("Motion LED")
            .withCategory("config")
            .withDescription("Flash on motion. Button feedback stays enabled. Changes may wait for the next wake-up."),
    ],
    fromZigbee: [{
        cluster,
        type: ["attributeReport", "readResponse"],
        convert: (_model, msg) => decode(msg.data),
    }],
    toZigbee: [{
        key: ["motion_led"],
        convertGet: async (entity) => {
            checkEndpoint(entity);
            await entity.read(cluster, attrs);
        },
        convertSet: async (entity, _key, value) => {
            checkEndpoint(entity);
            if (value !== "ON" && value !== "OFF") throw new Error("Expected ON or OFF");
            await entity.write(cluster, {[led]: {type: 0x10, value: value === "ON" ? 1 : 0}});
            const state = decode(await entity.read(cluster, attrs));
            if (state?.motion_led !== value) throw new Error("Motion LED did not confirm the requested state");
            return {state};
        },
    }],
};

// Inherit battery, occupancy, remote binding, power-on behavior, timeout and OTA.
const {zigbeeModel, ...original} = base;
module.exports = {
    ...original,
    model: boardModel,
    description: "HW500A A002 PIR motion sensor (ZTU)",
    fingerprint: [{modelID: boardModel, manufacturerName: "Tuya"}],
    extend: [...base.extend, motionLed],
};
