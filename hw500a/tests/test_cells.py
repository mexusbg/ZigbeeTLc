"""Host-side test for the generated HW500A power routine. No radio or GPIO access."""
from pathlib import Path
import subprocess
import tempfile
import sys

out = Path(sys.argv[1])
board = (out / "board_ts202.h").read_text().split("// UART")[0]
for pin in ("PC4", "PB6"):
    assert f"#define {pin}_OUTPUT_ENABLE 0" in board
    assert f"#define PULL_WAKEUP_SRC_{pin} PM_PIN_UP_DOWN_FLOAT" in board
assert "C5P" in board and "GPIO_PC5" in board
main = (out / "app_main.c").read_text()
routine = main[main.index("u16 hw500a_pc4_mv"):main.index("void read_sensor_and_show(void)")]
program = r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef uint16_t u16;
typedef uint32_t u32;
enum { C4P = 1 };
struct { u16 mv; } measured_battery;
struct { uint8_t batteryVoltage, batteryPercentage; } g_zcl_powerAttrs;
static int samples, sequence;
static u16 cell, rail = 3300;
static void battery_detect(int flag) {
    assert(flag == 0 && sequence == 0);
    measured_battery.mv = rail;
    sequence = 1;
}
static void adc_channel_init(int pin) {
    assert(pin == C4P && sequence == 1);
    sequence = 2;
}
static u16 get_adc_mv(int flag) {
    assert(!flag && sequence == 2);
#ifdef TRIM
    // Include a high and a low outlier in every burst.
    if (++samples == 1) return 3300;
    if (samples == 4) return 0;
    if (samples == 8) return 6000;
    return cell;
#else
    return samples++ ? cell : 3300;
#endif
}
""" + routine + r"""
static void sample(u16 mv) {
    sequence = samples = 0;
    cell = mv;
    hw500a_refresh_power();
#ifdef TRIM
    assert(samples == 9);
#else
    assert(samples == 5);
#endif
    assert(hw500a_pc4_mv == mv && hw500a_rail_mv == rail);
}
int main(void) {
    int last = 0;
    for (int i=0; i<=5000; ++i) {
        sample(i);
        int v = g_zcl_powerAttrs.batteryVoltage;
        int p = g_zcl_powerAttrs.batteryPercentage;
#ifdef USB_REPORT
        int fitted = (i * 1106 + 500) / 1000 - 235;
        if (fitted >= 1000 && i <= 3261) {
            assert(v == (fitted > 3300 ? 33 : (fitted+50)/100));
            assert(p == (fitted >= 3000 ? 200 : fitted <= 2200 ? 0 : (fitted-2200)/4));
        } else if (i > 3261 && i <= 3450) {
            assert(v == 33 && p == 200);
        } else assert(v == 255 && p == 255);
#endif
        if (v == 255) { assert(p == 255); continue; }
        assert(v >= 10 && v <= 36 && p >= last && p <= 200);
        last = p;
    }
    sample(0); assert(g_zcl_powerAttrs.batteryVoltage == 255);
#ifdef CALIBRATED
    sample(2563); assert(g_zcl_powerAttrs.batteryVoltage == 26 && g_zcl_powerAttrs.batteryPercentage == 50*2);
    sample(2931); assert(g_zcl_powerAttrs.batteryVoltage == 30 && g_zcl_powerAttrs.batteryPercentage == 100*2);
#ifdef USB_REPORT
    // Repeat the observed switch from bench to USB and back without clearing attributes.
    rail = 3335; sample(2563); assert(g_zcl_powerAttrs.batteryVoltage == 26);
    rail = 3333; sample(3268); assert(g_zcl_powerAttrs.batteryVoltage == 33 && g_zcl_powerAttrs.batteryPercentage == 200);
    rail = 3337; sample(3269); assert(g_zcl_powerAttrs.batteryVoltage == 33 && g_zcl_powerAttrs.batteryPercentage == 200);
    rail = 3336; sample(2931); assert(g_zcl_powerAttrs.batteryVoltage == 30);
    rail = 3335; sample(2563); assert(g_zcl_powerAttrs.batteryVoltage == 26 && g_zcl_powerAttrs.batteryPercentage == 100);
    rail = 2900; sample(3269); assert(g_zcl_powerAttrs.batteryVoltage == 255);
    rail = 3337; sample(3500); assert(g_zcl_powerAttrs.batteryPercentage == 255);
#else
    sample(3268); assert(g_zcl_powerAttrs.batteryVoltage == 255);
#endif
#else
    sample(2369); assert(g_zcl_powerAttrs.batteryVoltage == 26 && g_zcl_powerAttrs.batteryPercentage == 103);
    sample(2712); assert(g_zcl_powerAttrs.batteryVoltage == 30 && g_zcl_powerAttrs.batteryPercentage == 198);
#endif
#ifndef USB_REPORT
    sample(3300); assert(g_zcl_powerAttrs.batteryPercentage == 255);
#endif
    puts("PASS 5001 simulated inputs, rail isolation, first-sample discard and two bench points");
}
"""
program = "#define USB_REPORT\n#define TRIM\n#define CALIBRATED\n" + program
with tempfile.TemporaryDirectory() as tmp:
    exe = str(Path(tmp) / "check_cells")
    subprocess.run(["cc", "-Wall", "-Wextra", "-Werror", "-std=c99", "-x", "c", "-", "-o", exe],
                   input=program, text=True, check=True)
    subprocess.run([exe], check=True)
