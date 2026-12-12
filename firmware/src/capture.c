// Capture engine.
//
// PIO0 (GPIO 0-31):  SM0 logic capture, SM1 logic edge trigger.
// PIO1 (GPIO 16-47): SM0 ADC1 capture + clock, SM1 ADC2 capture + clock,
//                    SM2 waveform generator (awg.c), SM3 analog (comparator) trigger.
// Every stream writes into its own ring in `arena` through two DMA channels
// (data + address reload), so a ring can have any length. Core 1 starts all
// state machines in the same cycle, follows the write pointers, detects the
// trigger and stops the capture once the post-trigger part is in memory.
// The exact trigger sample is then searched in the data, so the reported
// position does not depend on how fast core 1 reacted.

#include <string.h>
#include "capture.h"
#include "board.h"
#include "ctrl.h"
#include "pico/stdlib.h"
#include "pico/multicore.h"
#include "hardware/pio.h"
#include "hardware/dma.h"
#include "hardware/clocks.h"
#include "instr.pio.h"

#define SM_LA      0
#define SM_LTRIG   1
#define SM_ADC1    0
#define SM_ADC2    1
#define SM_ATRIG   3

#define ADC_TOD_NS     25    // MS9280 data output delay, typical (no min/max given)
#define ADC_PIPELINE   3     // clock cycles of latency
#define SYNC_CYCLES    2     // GPIO input synchronizer
#define MIN_SAMPLES    1024
#define POLL_CHECKS    32    // pattern checks between pointer polls

static uint8_t arena[ARENA_BYTES] __attribute__((aligned(4)));

typedef struct {
    bool     on;
    PIO      pio;
    uint     sm, pc;
    int      dch, cch;
    uint8_t *base;
    uint32_t bytes, bps, samples, pre, post;
    uint32_t period;          // sys cycles per sample
    int64_t  t0;              // sys cycles from start to the analog instant of sample 0
    volatile uint32_t base_ptr;
    // live
    uint32_t last_off;
    uint64_t abs_bytes;
    // result
    uint64_t abs_total;
    uint32_t length;
    int32_t  trig_index;
    uint16_t trig_frac;
} stream_t;

static stream_t S[NUM_STREAMS];
static capture_config_t cfg;
static trigger_t trig = { .type = TRIG_NONE };
static bool configured;

static volatile uint8_t  state = CAP_IDLE;
static volatile bool     arm_req, stop_req;
static volatile uint32_t arm_timeout_ms;
static volatile uint8_t  forced, overrun, refined, stream_mask;

// RLE mode
static uint32_t *rle_rec;          // record ring
static uint32_t  rle_cap;          // records
static uint32_t  rle_pre_rec, rle_pre_samples, rle_window;

static uint o_la16, o_la8, o0_rise, o0_fall, o1_rise, o1_fall;
static int  o_adc = -1;
static uint16_t adc_insn[16];
static pio_program_t adc_prog = { .instructions = adc_insn, .origin = -1, .pio_version = 0 };

static uint32_t sys_hz(void) { return clock_get_hz(clk_sys); }

// ---------------------------------------------------------------- pointers

static inline void __not_in_flash_func(poll_stream)(stream_t *s) {
    uint32_t off = dma_hw->ch[s->dch].write_addr - (uint32_t)s->base;
    if (off >= s->bytes) off = 0;                    // reload in progress
    uint32_t d = off >= s->last_off ? off - s->last_off : off + s->bytes - s->last_off;
    s->abs_bytes += d;
    s->last_off = off;
}

static inline void __not_in_flash_func(poll_all)(void) {
    for (int i = 0; i < NUM_STREAMS; i++) if (S[i].on) poll_stream(&S[i]);
}

static inline uint64_t abs_samples(const stream_t *s) { return s->abs_bytes / s->bps; }

// ---------------------------------------------------------------- setup

static void ring_setup(stream_t *s) {
    s->base_ptr = (uint32_t)s->base;
    dma_channel_config c = dma_channel_get_default_config(s->dch);
    channel_config_set_transfer_data_size(&c, DMA_SIZE_32);
    channel_config_set_read_increment(&c, false);
    channel_config_set_write_increment(&c, true);
    channel_config_set_dreq(&c, pio_get_dreq(s->pio, s->sm, false));
    channel_config_set_chain_to(&c, s->cch);
    channel_config_set_high_priority(&c, true);
    dma_channel_configure(s->dch, &c, s->base, &s->pio->rxf[s->sm], s->bytes / 4, false);

    dma_channel_config k = dma_channel_get_default_config(s->cch);
    channel_config_set_transfer_data_size(&k, DMA_SIZE_32);
    channel_config_set_read_increment(&k, false);
    channel_config_set_write_increment(&k, false);
    channel_config_set_high_priority(&k, true);
    dma_channel_configure(s->cch, &k, &dma_hw->ch[s->dch].al2_write_addr_trig,
                          &s->base_ptr, 1, false);
}

static void in_sm_config(pio_sm_config *c, uint in_base, uint32_t div) {
    sm_config_set_in_pin_base(c, in_base);
    sm_config_set_in_shift(c, true, true, 32);
    sm_config_set_fifo_join(c, PIO_FIFO_JOIN_RX);
    sm_config_set_clkdiv_int_frac8(c, div, 0);
}

static void stop_hw(void) {
    pio_set_sm_multi_mask_enabled(pio1, (1u << SM_LA) | (1u << SM_LTRIG),
                                  (1u << SM_ADC1) | (1u << SM_ADC2) | (1u << SM_ATRIG), 0, false);
    for (int i = 0; i < NUM_STREAMS; i++) {
        dma_channel_abort(S[i].cch);
        dma_channel_abort(S[i].dch);
    }
}

// Builds the ADC program: P single-cycle instructions, clock high for the first
// P/2, "in pins, 8" at index `phase`.
static void build_adc_program(uint P, uint phase) {
    uint high = P / 2 < 2 ? 2 : P / 2;
    for (uint i = 0; i < P; i++) {
        uint op = (i == phase) ? pio_encode_in(pio_pins, 8) : pio_encode_nop();
        adc_insn[i] = (uint16_t)(op | pio_encode_sideset(1, i < high ? 1 : 0));
    }
    adc_prog.length = (uint8_t)P;
}

static int64_t floor_div(int64_t a, int64_t b) {
    int64_t q = a / b;
    return (a % b != 0 && ((a < 0) != (b < 0))) ? q - 1 : q;
}

// Time of the conversion that produced sample 0, for an ADC SM starting at index s0.
static int64_t adc_t0(uint P, uint k, uint phase, uint s0, uint32_t hz) {
    int64_t T = (int64_t)P * k;
    int64_t e0 = (int64_t)((P - s0) % P) * k;              // first rising edge
    int64_t in0 = (int64_t)((phase + P - s0) % P) * k;     // first read
    int64_t tod = ((int64_t)ADC_TOD_NS * hz + 500000000) / 1000000000;
    int64_t j0 = floor_div(in0 - SYNC_CYCLES - tod - e0, T);
    return e0 + (j0 - ADC_PIPELINE) * T;
}

static uint adc_default_phase(uint P, uint k, uint32_t hz) {
    int64_t T = (int64_t)P * k;
    int64_t tod = ((int64_t)ADC_TOD_NS * hz + 500000000) / 1000000000;
    int64_t t = (tod + T / 2 + SYNC_CYCLES) % T;           // middle of the valid window
    return (uint)(((t + k / 2) / k) % P);
}

int capture_configure(const capture_config_t *c) {
    if (capture_busy()) return ST_BUSY;
    uint32_t hz = sys_hz();
    bool la = c->la_samples != 0;
    uint32_t la_bps = c->la_channels == 16 ? 2 : 1;
    if (la) {
        if (c->la_channels != 8 && c->la_channels != 16) return ST_BAD_ARG;
        if (c->la_samples % 4 || c->la_samples < MIN_SAMPLES) return ST_BAD_ARG;
        if (c->la_div < 1 || c->la_div > 65535) return ST_BAD_ARG;
    }
    if (c->adc_mask > 3) return ST_BAD_ARG;
    if (c->adc_mask) {
        if (c->adc_samples % 4 || c->adc_samples < MIN_SAMPLES) return ST_BAD_ARG;
        if (c->adc_period < 4 || c->adc_period > 16) return ST_BAD_ARG;
        if (c->adc_div < 1 || c->adc_div > 65535) return ST_BAD_ARG;
        if ((uint64_t)hz > (uint64_t)ADC_MAX_HZ * c->adc_period * c->adc_div) return ST_BAD_ARG;
        if (c->adc_phase != 0xFF && c->adc_phase >= c->adc_period) return ST_BAD_ARG;
    }
    if (c->interleave && (c->adc_mask != 3 || c->adc_period % 2)) return ST_BAD_ARG;
    if (c->pretrig_pct > 100) return ST_BAD_ARG;
    if (!la && !c->adc_mask) return ST_BAD_ARG;
    if (c->la_mode > LA_MODE_RLE) return ST_BAD_ARG;
    bool rle = c->la_mode == LA_MODE_RLE;
    if (rle && (!la || c->la_channels != 16 || c->adc_mask)) return ST_BAD_ARG;
    uint64_t need = rle ? RLE_RING_BYTES : (la ? (uint64_t)c->la_samples * la_bps : 0) +
                    (uint64_t)c->adc_samples * __builtin_popcount(c->adc_mask);
    if (need > ARENA_BYTES) return ST_NO_MEM;

    stop_hw();
    configured = false;
    stream_mask = 0;
    state = CAP_IDLE;
    cfg = *c;

    uint8_t *p = arena;
    // logic
    stream_t *s = &S[STREAM_LA];
    s->on = la;
    if (la) {
        s->bps = la_bps; s->samples = c->la_samples; s->bytes = c->la_samples * la_bps;
        if (rle) { s->samples = RLE_RING_BYTES / 2; s->bytes = RLE_RING_BYTES; }
        s->base = p; p += s->bytes;
        s->period = c->la_div;
        s->t0 = -SYNC_CYCLES;
        s->pc = la_bps == 2 ? o_la16 : o_la8;
        pio_sm_config sc = la_bps == 2 ? la16_program_get_default_config(o_la16)
                                       : la8_program_get_default_config(o_la8);
        in_sm_config(&sc, PIN_LA_BASE, c->la_div);
        pio_sm_init(pio0, SM_LA, s->pc, &sc);
        ring_setup(s);
    }

    // ADCs
    if (o_adc >= 0) { pio_remove_program(pio1, &adc_prog, (uint)o_adc); o_adc = -1; }
    if (c->adc_mask) {
        uint P = c->adc_period, k = c->adc_div;
        uint phase = c->adc_phase == 0xFF ? adc_default_phase(P, k, hz) : c->adc_phase;
        build_adc_program(P, phase);
        if (!pio_can_add_program(pio1, &adc_prog)) return ST_HW_ERROR;
        o_adc = pio_add_program(pio1, &adc_prog);
        for (int ch = 0; ch < 2; ch++) {
            s = &S[STREAM_CH1 + ch];
            s->on = c->adc_mask & (1u << ch);
            if (!s->on) continue;
            uint s0 = (ch == 1 && c->interleave) ? P / 2 : 0;
            s->bps = 1; s->samples = c->adc_samples; s->bytes = c->adc_samples;
            s->base = p; p += s->bytes;
            s->period = P * k;
            s->t0 = adc_t0(P, k, phase, s0, hz);
            s->pc = (uint)o_adc + s0;
            pio_sm_config sc = pio_get_default_sm_config();
            sm_config_set_wrap(&sc, (uint)o_adc, (uint)o_adc + P - 1);
            sm_config_set_sideset(&sc, 1, false, false);
            sm_config_set_sideset_pin_base(&sc, ch ? PIN_ADC2_CLK : PIN_ADC1_CLK);
            in_sm_config(&sc, ch ? PIN_ADC2_BASE : PIN_ADC1_BASE, k);
            pio_sm_init(pio1, s->sm, s->pc, &sc);
            ring_setup(s);
        }
    } else {
        S[STREAM_CH1].on = S[STREAM_CH2].on = false;
    }
    ctrl_set_interleave(c->interleave);

    for (int i = 0; i < NUM_STREAMS; i++) {
        if (!S[i].on) continue;
        S[i].pre = (uint32_t)((uint64_t)S[i].samples * c->pretrig_pct / 100);
        S[i].post = S[i].samples - S[i].pre;
    }
    if (rle) {
        rle_rec = (uint32_t *)p;
        rle_cap = (ARENA_BYTES - RLE_RING_BYTES) / 4;
        rle_pre_rec = (uint32_t)((uint64_t)rle_cap * c->pretrig_pct / 100);
        rle_window = c->la_samples;
        rle_pre_samples = (uint32_t)((uint64_t)c->la_samples * c->pretrig_pct / 100);
    }
    configured = true;
    return ST_OK;
}

int capture_set_trigger(const trigger_t *t) {
    if (capture_busy()) return ST_BUSY;
    if (t->type > TRIG_CH2 || t->edge > EDGE_FALLING || t->channel > 15 || t->level > 255)
        return ST_BAD_ARG;
    if (t->type == TRIG_CH1 || t->type == TRIG_CH2) {
        // comparator: TRIG high while V_ADC < THR (input above level; the chain inverts)
        uint32_t mv2 = ((uint32_t)t->level * 2 + 1) * ADC_FULL_SCALE_MV / 512; // code center, mV
        uint32_t code = mv2 * 1000 / MCP4728_LSB_UV;
        if (code > 4095) code = 4095;
        if (!ctrl_set_dac(t->type == TRIG_CH1 ? 2 : 3, (uint16_t)code)) return ST_HW_ERROR;
    }
    trig = *t;
    return ST_OK;
}

int capture_arm(uint32_t timeout_ms) {
    if (!configured) return ST_NOT_READY;
    if (capture_busy()) return ST_BUSY;
    stream_mask = 0;
    arm_timeout_ms = timeout_ms;
    stop_req = false;
    state = CAP_PRETRIG;
    __dmb();
    arm_req = true;
    ctrl_led(1, true);
    return ST_OK;
}

void capture_stop(void) { if (capture_busy()) stop_req = true; }

bool capture_busy(void) {
    uint8_t st = state;
    return st == CAP_PRETRIG || st == CAP_WAIT_TRIG || st == CAP_POST || arm_req;
}

void capture_reset_after_clock_change(void) {
    stop_hw();
    configured = false;
    stream_mask = 0;
    state = CAP_IDLE;
}

// ---------------------------------------------------------------- data access

// ADC pins are wired MSB-first (see board.h): the raw byte has reversed bit order.
static inline uint32_t adc_code(uint32_t raw) {
#if ADC_BITS_REVERSED
    uint32_t r;
    __asm__("rbit %0, %1" : "=r"(r) : "r"(raw));
    return r >> 24;
#else
    return raw & 0xFF;
#endif
}

static inline bool is_adc(const stream_t *s) { return s != &S[STREAM_LA]; }

static inline uint32_t sample_at(const stream_t *s, uint64_t abs) {
    uint32_t off = (uint32_t)((abs * s->bps) % s->bytes);
    if (s->bps == 2) return *(const uint16_t *)(s->base + off);
    return is_adc(s) ? adc_code(s->base[off]) : s->base[off];
}

static uint64_t window_start(const stream_t *s) { return s->abs_total - s->length; }

// Returns the abs index of the trigger event closest to `approx`, or -1.
static int64_t refine(const stream_t *s, int ref, uint64_t approx) {
    uint64_t lo = window_start(s) + 1, hi = s->abs_total;
    uint64_t a = approx > 512 ? approx - 512 : 0, b = approx + 64;
    if (a < lo) a = lo;
    if (b > hi) b = hi;
    int64_t best = -1, target = (int64_t)approx - 4, bestd = INT64_MAX;
    uint32_t gmask = 0, gval = 0, level = trig.level;
    if (ref == STREAM_LA) {
        if (trig.type == TRIG_LA_EDGE) {
            gmask = 1u << (LA_GPIO[trig.channel] - PIN_LA_BASE);
            gval = trig.edge == EDGE_RISING ? gmask : 0;
        } else {
            gmask = ctrl_la_to_gpio_mask(trig.mask);
            gval = ctrl_la_to_gpio_mask(trig.value) & gmask;
        }
        if (s->bps == 1 && (gmask & 0xFF00)) return -1;     // channel not captured
    }
    for (uint64_t j = a; j < b; j++) {
        uint32_t x0 = sample_at(s, j - 1), x1 = sample_at(s, j);
        bool hit;
        if (ref == STREAM_LA) {
            if (trig.type == TRIG_LA_EDGE) hit = ((x0 ^ x1) & gmask) && (x1 & gmask) == gval;
            else hit = (x1 & gmask) == gval && (x0 & gmask) != gval;
        } else {
            // input rising = ADC code falling through the level (inverting front end)
            hit = trig.edge == EDGE_RISING ? (x0 >= level && x1 < level)
                                           : (x0 < level && x1 >= level);
        }
        if (hit) {
            int64_t d = (int64_t)j - target; if (d < 0) d = -d;
            if (d < bestd) { bestd = d; best = (int64_t)j; }
        }
    }
    return best;
}

static void finish(int ref, uint64_t approx_ref) {
    uint8_t mask = 0, ovr = 0;
    for (int i = 0; i < NUM_STREAMS; i++) {
        stream_t *s = &S[i];
        if (!s->on) continue;
        mask |= 1u << i;
        s->abs_total = abs_samples(s);
        s->length = s->abs_total < s->samples ? (uint32_t)s->abs_total : s->samples;
        uint32_t stall = (s->pio->fdebug >> (PIO_FDEBUG_RXSTALL_LSB + s->sm)) & 1;
        if (stall) ovr |= 1u << i;
    }
    stream_t *r = &S[ref];
    int64_t idx = (int64_t)approx_ref;
    refined = 0;
    if (!forced && ((ref == STREAM_LA && (trig.type == TRIG_LA_EDGE || trig.type == TRIG_LA_PATTERN)) ||
                    (ref == STREAM_CH1 && trig.type == TRIG_CH1) ||
                    (ref == STREAM_CH2 && trig.type == TRIG_CH2))) {
        int64_t f = refine(r, ref, approx_ref);
        if (f >= 0) { idx = f; refined = 1; }
    }
    int64_t t_trig = r->t0 + idx * (int64_t)r->period;      // sys cycles since start
    for (int i = 0; i < NUM_STREAMS; i++) {
        stream_t *s = &S[i];
        if (!s->on) continue;
        int64_t q = floor_div((t_trig - s->t0) * 65536, (int64_t)s->period);
        int64_t whole = floor_div(q, 65536);
        int64_t ti = whole - (int64_t)window_start(s);
        if (ti > INT32_MAX) ti = INT32_MAX;
        if (ti < INT32_MIN) ti = INT32_MIN;
        s->trig_index = (int32_t)ti;
        s->trig_frac = (uint16_t)(q - whole * 65536);
    }
    overrun = ovr;
    stream_mask = mask;
}

// ---------------------------------------------------------------- core 1

static bool __not_in_flash_func(timed_out)(uint32_t t_start) {
    uint32_t to = arm_timeout_ms;
    return to && (time_us_32() - t_start) >= to * 1000u;
}

static void __not_in_flash_func(run_capture)(void) {
    uint32_t m0 = 0, m1 = 0, dmask = 0;
    PIO tp = NULL; uint tsm = 0;          // trigger SM in use (declared before any goto)
    forced = 0;
    for (int i = 0; i < NUM_STREAMS; i++) {
        stream_t *s = &S[i];
        if (!s->on) continue;
        s->last_off = 0; s->abs_bytes = 0;
        dma_channel_set_write_addr(s->dch, s->base, false);
        dma_channel_set_trans_count(s->dch, s->bytes / 4, false);
        pio_sm_clear_fifos(s->pio, s->sm);
        pio_sm_restart(s->pio, s->sm);
        pio_sm_clkdiv_restart(s->pio, s->sm);
        if (i != STREAM_LA) pio_sm_exec(s->pio, s->sm, pio_encode_nop() | pio_encode_sideset(1, 0));
        pio_sm_exec(s->pio, s->sm, pio_encode_jmp(s->pc));
        s->pio->fdebug = 1u << (PIO_FDEBUG_RXSTALL_LSB + s->sm);
        dmask |= 1u << s->dch;
        if (i == STREAM_LA) m0 |= 1u << s->sm; else m1 |= 1u << s->sm;
    }
    dma_start_channel_mask(dmask);
    pio_enable_sm_multi_mask_in_sync(pio1, m0, m1, 0);

    // reference stream for timing: the one that holds the trigger signal if possible
    int ref = -1;
    if ((trig.type == TRIG_LA_EDGE || trig.type == TRIG_LA_PATTERN) && S[STREAM_LA].on) ref = STREAM_LA;
    if (trig.type == TRIG_CH1 && S[STREAM_CH1].on) ref = STREAM_CH1;
    if (trig.type == TRIG_CH2 && S[STREAM_CH2].on && !cfg.interleave) ref = STREAM_CH2;
    if (ref < 0) for (int i = 0; i < NUM_STREAMS; i++) if (S[i].on) { ref = i; break; }

    // 1. pre-trigger
    for (;;) {
        poll_all();
        if (stop_req) goto abort;
        bool full = true;
        for (int i = 0; i < NUM_STREAMS; i++)
            if (S[i].on && abs_samples(&S[i]) < (uint64_t)S[i].pre + 8) full = false;
        if (full) break;
    }

    // 2. trigger
    state = CAP_WAIT_TRIG;
    uint32_t t_wait = time_us_32();
    if (trig.type == TRIG_LA_EDGE || trig.type == TRIG_CH1 || trig.type == TRIG_CH2) {
        bool la = trig.type == TRIG_LA_EDGE;
        tp = la ? pio0 : pio1; tsm = la ? SM_LTRIG : SM_ATRIG;
        uint pin = la ? LA_GPIO[trig.channel] : (trig.type == TRIG_CH1 ? PIN_TRIG1 : PIN_TRIG2);
        uint off = trig.edge == EDGE_RISING ? (la ? o0_rise : o1_rise) : (la ? o0_fall : o1_fall);
        pio_sm_config c = trig_rise_program_get_default_config(off);
        sm_config_set_wrap(&c, off, off + 3);
        sm_config_set_in_pin_base(&c, pin);
        pio_sm_init(tp, tsm, off, &c);
        pio_interrupt_clear(tp, 0);
        pio_sm_set_enabled(tp, tsm, true);
        for (;;) {
            poll_all();
            if (stop_req) goto abort;
            if (pio_interrupt_get(tp, 0)) break;
            if (timed_out(t_wait)) { forced = 1; break; }
        }
    } else if (trig.type == TRIG_LA_PATTERN) {
        uint32_t gm = ctrl_la_to_gpio_mask(trig.mask);
        uint32_t gv = ctrl_la_to_gpio_mask(trig.value) & gm;
        bool armed = false;     // pattern must be absent first, then appear
        for (;;) {
            poll_all();
            if (stop_req) goto abort;
            if (timed_out(t_wait)) { forced = 1; break; }
            bool hit = false;
            for (int n = 0; n < POLL_CHECKS; n++) {
                bool m = (sio_hw->gpio_in & gm) == gv;
                if (!armed) { if (!m) armed = true; }
                else if (m) { hit = true; break; }
            }
            if (hit) break;
        }
    } else {
        forced = 1;
    }
    poll_stream(&S[ref]);
    uint64_t approx = abs_samples(&S[ref]);
    if (tp) pio_sm_set_enabled(tp, tsm, false);

    // 3. post-trigger: wait until every stream has its post part
    state = CAP_POST;
    int64_t t_trig = S[ref].t0 + (int64_t)approx * S[ref].period;
    for (;;) {
        poll_all();
        if (stop_req) goto abort;
        bool done = true;
        for (int i = 0; i < NUM_STREAMS; i++) {
            stream_t *s = &S[i];
            if (!s->on) continue;
            int64_t est = (t_trig - s->t0) / (int64_t)s->period;
            if ((int64_t)abs_samples(s) < est + (int64_t)s->post + 64) done = false;
        }
        if (done) break;
    }

    // 4. stop: SMs first, let DMA drain the FIFOs, then the rings
    pio_set_sm_multi_mask_enabled(pio1, m0, m1, 0, false);
    for (int i = 0; i < NUM_STREAMS; i++) {
        stream_t *s = &S[i];
        if (!s->on) continue;
        for (int n = 0; n < 1000 && !pio_sm_is_rx_fifo_empty(s->pio, s->sm); n++) tight_loop_contents();
    }
    busy_wait_at_least_cycles(200);
    poll_all();
    for (int i = 0; i < NUM_STREAMS; i++) {
        if (!S[i].on) continue;
        dma_channel_abort(S[i].cch);
        dma_channel_abort(S[i].dch);
    }
    finish(ref, approx);
    state = CAP_DONE;
    return;

abort:
    if (tp) pio_sm_set_enabled(tp, tsm, false);
    stop_hw();
    stream_mask = 0;
    state = CAP_IDLE;
}

// ---------------------------------------------------------------- RLE (changes only)
//
// The logic SM fills a 32 KB raw ring as usual; core 1 reads it behind the DMA and
// writes one record per run of identical samples. The trigger is evaluated on every
// transition, so its position is exact. Limited by core 1 (a few tens of MS/s when the
// lines are quiet, less with many transitions): falling behind sets the overrun flag.

static void __not_in_flash_func(run_rle)(void) {
    stream_t *s = &S[STREAM_LA];
    // the previous capture may have left the LA stream describing the record ring
    s->base = arena; s->bytes = RLE_RING_BYTES; s->bps = 2;
    s->last_off = 0; s->abs_bytes = 0;
    forced = 0; refined = 0; overrun = 0;
    dma_channel_set_write_addr(s->dch, s->base, false);
    dma_channel_set_trans_count(s->dch, s->bytes / 4, false);
    s->base_ptr = (uint32_t)s->base;
    pio_sm_clear_fifos(pio0, SM_LA);
    pio_sm_restart(pio0, SM_LA);
    pio_sm_clkdiv_restart(pio0, SM_LA);
    pio_sm_exec(pio0, SM_LA, pio_encode_jmp(s->pc));
    pio0->fdebug = 1u << (PIO_FDEBUG_RXSTALL_LSB + SM_LA);
    dma_channel_start(s->dch);
    pio_sm_set_enabled(pio0, SM_LA, true);

    const uint16_t *raw = (const uint16_t *)arena;
    const uint32_t mask = RLE_RING_BYTES / 2 - 1;
    uint32_t gm = 0, gv = 0;
    uint8_t type = trig.type;
    if (type == TRIG_LA_EDGE) {
        gm = 1u << (LA_GPIO[trig.channel] - PIN_LA_BASE);
        gv = trig.edge == EDGE_RISING ? gm : 0;
    } else if (type == TRIG_LA_PATTERN) {
        gm = ctrl_la_to_gpio_mask(trig.mask);
        gv = ctrl_la_to_gpio_mask(trig.value) & gm;
    } else if (type != TRIG_NONE) {
        type = TRIG_NONE;               // analog triggers need the ADCs: not in this mode
    }

    uint64_t done = 0;                  // samples encoded
    uint64_t nrec = 0;                  // records written
    uint64_t trig_rec = 0, trig_abs = 0;
    bool armed = false, triggered = false, have = false;
    uint32_t cur = 0, run = 0;
    uint32_t t_wait = 0;
    uint8_t ovr = 0;

    for (;;) {
        poll_stream(s);
        uint64_t avail_s = s->abs_bytes / 2 - done;
        if (avail_s > mask - 1024) {            // DMA is about to lap the encoder
            ovr = 1;
            done = s->abs_bytes / 2 - 1024;     // skip ahead; the gap is reported as overrun
            avail_s = 1024;
        }
        uint32_t i = (uint32_t)done & mask;
        for (uint32_t n = 0; n < avail_s; n++) {
            uint32_t v = raw[i];
            i = (i + 1) & mask;
            if (!have) { cur = v; run = 1; have = true; continue; }
            if (v == cur) {
                if (++run == 65536) { rle_rec[nrec++ % rle_cap] = cur | 0xFFFF0000u; run = 0; }
                continue;
            }
            if (run) rle_rec[nrec++ % rle_cap] = cur | ((run - 1) << 16);
            if (armed && !triggered && type != TRIG_NONE) {
                bool hit = type == TRIG_LA_EDGE ? (((cur ^ v) & gm) && (v & gm) == gv)
                                                : ((v & gm) == gv && (cur & gm) != gv);
                if (hit) { triggered = true; trig_rec = nrec; trig_abs = done + n; state = CAP_POST; }
            }
            cur = v; run = 1;
        }
        done += avail_s;

        if (stop_req) {
            pio_sm_set_enabled(pio0, SM_LA, false);
            dma_channel_abort(s->cch); dma_channel_abort(s->dch);
            stream_mask = 0; state = CAP_IDLE;
            return;
        }
        if (!armed && (nrec >= rle_pre_rec || done >= rle_pre_samples)) {
            armed = true; state = CAP_WAIT_TRIG; t_wait = time_us_32();
        }
        if (armed && !triggered && (type == TRIG_NONE || timed_out(t_wait))) {
            triggered = true; forced = 1;
            if (run) { rle_rec[nrec++ % rle_cap] = cur | ((run - 1) << 16); run = 0; }
            trig_rec = nrec; trig_abs = done;
            state = CAP_POST;
        }
        if (triggered && (nrec - trig_rec >= rle_cap - rle_pre_rec ||
                          done - trig_abs >= (uint64_t)(rle_window - rle_pre_samples)))
            break;
    }
    pio_sm_set_enabled(pio0, SM_LA, false);
    dma_channel_abort(s->cch); dma_channel_abort(s->dch);
    if (run) rle_rec[nrec++ % rle_cap] = cur | ((run - 1) << 16);
    if ((pio0->fdebug >> (PIO_FDEBUG_RXSTALL_LSB + SM_LA)) & 1) ovr = 1;

    // describe the record ring as the LA stream (4-byte "samples") for READ
    s->base = (uint8_t *)rle_rec; s->bytes = rle_cap * 4; s->bps = 4;
    s->abs_total = nrec;
    s->length = nrec < rle_cap ? (uint32_t)nrec : rle_cap;
    int64_t ti = (int64_t)trig_rec - (int64_t)(nrec - s->length);
    s->trig_index = ti < 0 ? -1 : (int32_t)ti;
    s->trig_frac = 0;
    refined = !forced;
    overrun = ovr;
    stream_mask = 1u << STREAM_LA;
    state = CAP_DONE;
}

static void __not_in_flash_func(core1_main)(void) {
    multicore_lockout_victim_init();
    for (;;) {
        while (!arm_req) tight_loop_contents();
        if (cfg.la_mode == LA_MODE_RLE) run_rle(); else run_capture();
        arm_req = false;
    }
}

// ---------------------------------------------------------------- init / status

void capture_init(void) {
    pio_set_gpio_base(pio1, 16);
    pio_sm_claim(pio0, SM_LA);   pio_sm_claim(pio0, SM_LTRIG);
    pio_sm_claim(pio1, SM_ADC1); pio_sm_claim(pio1, SM_ADC2); pio_sm_claim(pio1, SM_ATRIG);
    o_la16 = pio_add_program(pio0, &la16_program);
    o_la8 = pio_add_program(pio0, &la8_program);
    o0_rise = pio_add_program(pio0, &trig_rise_program);
    o0_fall = pio_add_program(pio0, &trig_fall_program);
    o1_rise = pio_add_program(pio1, &trig_rise_program);
    o1_fall = pio_add_program(pio1, &trig_fall_program);

    S[STREAM_LA].pio = pio0;  S[STREAM_LA].sm = SM_LA;
    S[STREAM_CH1].pio = pio1; S[STREAM_CH1].sm = SM_ADC1;
    S[STREAM_CH2].pio = pio1; S[STREAM_CH2].sm = SM_ADC2;
    for (int i = 0; i < NUM_STREAMS; i++) {
        S[i].dch = dma_claim_unused_channel(true);
        S[i].cch = dma_claim_unused_channel(true);
    }
    // ADC clocks: PIO1 outputs, idle low
    const uint clk[2] = { PIN_ADC1_CLK, PIN_ADC2_CLK };
    for (int ch = 0; ch < 2; ch++) {
        pio_gpio_init(pio1, clk[ch]);
        pio_sm_set_pins_with_mask64(pio1, SM_ADC1 + ch, 0, 1ull << clk[ch]);
        pio_sm_set_pindirs_with_mask64(pio1, SM_ADC1 + ch, 1ull << clk[ch], 1ull << clk[ch]);
    }
    multicore_launch_core1(core1_main);
}

void capture_status(status_t *st) {
    memset(st, 0, sizeof *st);
    st->state = state;
    st->forced = forced;
    st->stream_mask = stream_mask;
    st->overrun = overrun;
    st->trig_refined = refined;
    st->sys_hz = sys_hz();
    for (int i = 0; i < NUM_STREAMS; i++) {
        if (!(stream_mask & (1u << i))) continue;
        st->stream[i].length = S[i].length;
        st->stream[i].trig_index = S[i].trig_index;
        st->stream[i].trig_frac = S[i].trig_frac;
        st->stream[i].period_cycles = S[i].period;
    }
}

// ---------------------------------------------------------------- reading

int capture_read_begin(read_ctx_t *r, const read_t *q, uint32_t *bytes) {
    if (state != CAP_DONE) return ST_NOT_READY;
    if (q->stream >= NUM_STREAMS || !(stream_mask & (1u << q->stream))) return ST_BAD_ARG;
    const stream_t *s = &S[q->stream];
    uint64_t span = q->mode == READ_RAW ? (uint64_t)q->count
                  : (uint64_t)q->count * (q->step ? q->step : 1);
    if (q->mode > READ_MINMAX || (q->mode == READ_MINMAX && !q->step)) return ST_BAD_ARG;
    if (q->mode == READ_MINMAX && s->bps == 4) return ST_BAD_ARG;      // RLE records
    if ((uint64_t)q->offset + span > s->length) return ST_BAD_ARG;
    r->stream = q->stream; r->mode = q->mode; r->step = q->step;
    r->next = q->offset;
    r->end = (uint32_t)(q->offset + span);
    *bytes = q->mode == READ_RAW ? q->count * s->bps : q->count * 2 * s->bps;
    return ST_OK;
}

uint32_t capture_read_chunk(read_ctx_t *r, uint8_t *dst, uint32_t max) {
    const stream_t *s = &S[r->stream];
    uint64_t w0 = window_start(s);
    uint32_t n = 0;
    if (r->mode == READ_RAW) {
        while (r->next < r->end && n < max) {
            uint32_t off = (uint32_t)(((w0 + r->next) * s->bps) % s->bytes);
            uint32_t len = (r->end - r->next) * s->bps;
            if (len > s->bytes - off) len = s->bytes - off;
            if (len > max - n) len = (max - n) / s->bps * s->bps;
            if (!len) break;
            if (is_adc(s) && ADC_BITS_REVERSED)
                for (uint32_t i = 0; i < len; i++) dst[n + i] = (uint8_t)adc_code(s->base[off + i]);
            else
                memcpy(dst + n, s->base + off, len);
            n += len;
            r->next += len / s->bps;
        }
    } else {
        uint32_t bin = 2 * s->bps;
        while (r->next < r->end && n + bin <= max) {
            uint32_t lo = 0xFFFF, hi = 0, a = 0xFFFF, o = 0;
            for (uint32_t i = 0; i < r->step; i++) {
                uint32_t x = sample_at(s, w0 + r->next + i);
                if (x < lo) lo = x;
                if (x > hi) hi = x;
                a &= x; o |= x;
            }
            if (r->stream != STREAM_LA) { dst[n++] = (uint8_t)lo; dst[n++] = (uint8_t)hi; }
            else if (s->bps == 1) { dst[n++] = (uint8_t)a; dst[n++] = (uint8_t)o; }
            else { memcpy(dst + n, &a, 2); memcpy(dst + n + 2, &o, 2); n += 4; }
            r->next += r->step;
        }
    }
    return n;
}
