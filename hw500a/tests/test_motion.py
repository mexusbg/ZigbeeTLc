"""Compile the generated key, PIR and timer logic against simulated GPIO."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

out = Path(sys.argv[1])
ui = (out/'app_ui.c').read_text()
pir = (out/'sensor_pir.c').read_text()
cfg = (out/'app_EpCfg.c').read_text()
assert 'occupancy_save.delay ? occupancy_save.delay : 1' in cfg
assert 'if (!zcl_occupAttr.delay) zcl_occupAttr.delay = 1;' in cfg
assert (out/'board_ts202.h').read_text().split('DEF_OCCUPANCY_DELAY')[1].split()[0]=='10'
assert 'BUTTON_ZIGBEE_RESET_MS\t\t6900' in (out/'app_ui.h').read_text()

c = r"""
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
typedef uint32_t u32;
typedef uint8_t u8;
typedef int s32, zcl_onOffAttr_t;
static u32 tick, fast, blinks, timer, leaves, resets, sleeps;
static u8 input, key = 1;
struct { u8 linkDown,keyPressed,key_on_flag,reportFlg; u32 keyPressedTime; void *timerKeyEvt; } g_sensorAppCtx;
struct { u8 occupancy, led_motion, state; unsigned delay; void *timerEvt; } zcl_occupAttr;
#define CLOCK_16M_SYS_TIMER_CLK_1S 16000000U
#define BUTTON_ZIGBEE_RESET_MS 6900
#define USE_BLINK_LED 1
#define PIR_ON 1
#define BUTTON1_ON 0
#define BUTTON1_OFF 1
#define FLG_CHECK_REPORT 1
#define GPIO_PIR 1
#define BUTTON1 2
#define gpio_read(pin) ((pin)==GPIO_PIR?input:key)
#define clock_time() tick
#define clock_time_exceed(t,u) ((u32)(tick-(t)) > (u)*16U)
#define TL_ZB_TIMER_SCHEDULE(cb,arg,t) (timer=(t), (void*)1)
#define TL_ZB_TIMER_CANCEL(x) (*(x)=NULL)
#define light_blink_start(n,a,b) (blinks=(n))
#define light_blink_stop() (blinks=0)
#define light_off()
#define light_on()
#define zb_isDeviceJoinedNwk() 1
#define zb_isDeviceFactoryNew() 0
#define app_fastPollWindow(ms) (fast=(ms))
#define app_set_thb_report()
#define app_rejoinNow()
#define tl_bdbReset2FN() (++leaves)
#define nv_resetModule(x) (++resets)
#define drv_pm_longSleep(a,b,c) (++sleeps)
#define zcl_onoffAttrGet() NULL
void hw500a_refresh_power(void) {}
void task_keys(void);
""" + pir[pir.index('#if !USE_SENSOR_XBR818'):pir.rindex('#endif')] + ui[ui.index('static s32 keyTimerCb'):] + r"""
static void advance(unsigned ms) { tick+=16000U*ms; task_pir(); task_keys(); }
int main(void) {
    zcl_occupAttr.delay=3; zcl_occupAttr.led_motion=1;
#ifdef V148
    // Immediate mode, including pulses shorter than the minimum.
    assert(hw500a_immediate==1);
    input=1; advance(1); assert(!zcl_occupAttr.timerEvt && zcl_occupAttr.occupancy);
    input=0; advance(137); assert(hw500a_pulse_ms==137 && !zcl_occupAttr.occupancy);
    input=1; advance(1); input=0; advance(35251);
    assert(hw500a_pulse_ms==35251 && !zcl_occupAttr.occupancy);
    hw500a_immediate=0;
    input=1; advance(1); input=0; advance(200);
    assert(zcl_occupAttr.occupancy && zcl_occupAttr.timerEvt && timer==3000);
    advance(2800); assert(occupancyTimerCb(NULL)==-1 && !zcl_occupAttr.occupancy);
    input=1; advance(1); input=0; advance(300); input=1; advance(500);
    assert(hw500a_edges==5 && zcl_occupAttr.occupancy && zcl_occupAttr.timerEvt);
    advance(3000); assert(occupancyTimerCb(NULL)==-1 && zcl_occupAttr.occupancy && !zcl_occupAttr.timerEvt);
    advance(117000); assert(hw500a_high);
    advance(200000); input=0; advance(20);
    assert(!hw500a_high && !zcl_occupAttr.occupancy && hw500a_pulse_ms==320020);
    assert(hw500a_seconds==359);
    blinks=0; zcl_occupAttr.led_motion=0; input=1; advance(1);
    assert(!blinks && hw500a_edges==6);
#else
    input=1; advance(1);
    assert(hw500a_edges==1 && timer==3000 && zcl_occupAttr.occupancy && blinks==1);
    input=0; advance(500); input=1; advance(500);
    assert(hw500a_edges==2 && zcl_occupAttr.occupancy);
    advance(119000); assert(!hw500a_high);
    advance(1000); assert(hw500a_high && !occupancyTimerCb(NULL) && zcl_occupAttr.occupancy);
    input=0; advance(50); assert(!hw500a_high);
    assert(occupancyTimerCb(NULL)==-1 && !zcl_occupAttr.occupancy);
    advance(240000); assert(hw500a_seconds==361);
    blinks=0; zcl_occupAttr.led_motion=0; input=1; advance(1);
    assert(!blinks && hw500a_edges==3);
#endif
    key=0; advance(1); key=1; advance(220); assert(fast==20000);
    key=0; advance(360); key=1; advance(230);
    assert(fast==180000 && blinks==3 && !leaves && !resets);
    key=0; advance(2500); advance(6800); assert(!leaves);
    advance(200); assert(leaves==1 && !resets);
    key=1; advance(1); assert(sleeps==1 && !resets);
    key=0; advance(3000); advance(7000); advance(8000);
    assert(leaves==2 && resets==1 && sleeps==2);
}
"""
c = '#define V148\n' + c
assert 'hw500a_immediate = !(occupancy_save.led_motion & 2)' in cfg
assert 'occupancy_save.led_motion = flags;' in cfg
with TemporaryDirectory() as tmp:
    exe = str(Path(tmp)/'test')
    subprocess.run(['cc','-std=c99','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
    subprocess.run([exe],check=True)
print('PASS occupancy, repeated edges, stuck-high, timer wrap, LED, taps, 7s leave and 15s reset')
