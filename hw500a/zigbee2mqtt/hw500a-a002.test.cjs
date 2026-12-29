"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const zhc = require("zigbee-herdsman-converters");
const definition = require("./hw500a-a002.cjs");
test("Portable HW500A converter does not claim stock or legacy devices", async () => {
    const device = {ieeeAddr: "0x00000000000000ab", type: "EndDevice", manufacturerName: "Tuya", modelID: "HW500A-A002"};
    zhc.addExternalDefinition(definition);
    const d = await zhc.findByDevice(device);
    assert.equal(d.model, device.modelID);
    assert.equal(d.ota,true);
    for (const key of ["voltage","battery","occupancy","motion_led","pir_timeout"]) {
        assert.ok(d.exposes.some(e=>e.property===key));
    }
    for (const change of [{modelID:"TS202PIR1-z"}, {modelID:"TS0202"}, {manufacturerName:"Other"}]) {
        const other = await zhc.findByDevice({...device,...change});
        assert.notEqual(other?.model, device.modelID);
    }
    const tx = d.toZigbee.find(c=>c.key.includes("motion_led"));
    let value;
    const endpoint={ID:1,deviceIeeeAddress:device.ieeeAddr,
        async write(cluster,p){value=p[20745].value;},async read(){return {20745:value};}};
    for (const requested of ["ON","OFF"]) {
        const result=await tx.convertSet(endpoint,"motion_led",requested);
        assert.equal(result.state.motion_led,requested);
    }
});
