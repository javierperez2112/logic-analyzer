// instrumento firmware: USB links, command dispatch, main loop (core 0).
#include <string.h>
#include "pico/stdlib.h"
#include "pico/unique_id.h"
#include "pico/bootrom.h"
#include "hardware/clocks.h"
#include "hardware/vreg.h"
#include "hardware/i2c.h"
#include "tusb.h"
#include "board.h"
#include "proto.h"
#include "ctrl.h"
#include "capture.h"
#include "awg.h"
#include "uart_bridge.h"
#include "calib.h"

#define FW_VERSION 0x0001
#define PROTO_CDC_ITF 0

enum { LINK_VENDOR, LINK_CDC, NUM_LINKS };

typedef struct {
    uint8_t  rx[sizeof(proto_hdr_t) + PROTO_MAX_PAYLOAD];
    uint32_t rx_n;
    uint8_t  tx[sizeof(proto_hdr_t) + 1 + CAL_BLOB_MAX];
    uint32_t tx_n, tx_pos;
    read_ctx_t rd;
    uint32_t stream_left;
} link_t;

static link_t links[NUM_LINKS];
static uint8_t scratch[1024];
static bool hw_ok;
static bool reboot_pending;
static absolute_time_t reboot_at;

// ---------------------------------------------------------------- transport

// CDC: TinyUSB overwrites its TX FIFO while DTR is low, so the host must assert DTR
// (pyserial does by default; MATLAB: setDTR(s, true)). Until then responses wait.
static uint32_t link_avail(int l) {
    if (l == LINK_VENDOR) return tud_vendor_write_available();
    return tud_cdc_n_connected(PROTO_CDC_ITF) ? tud_cdc_n_write_available(PROTO_CDC_ITF) : 0;
}
static uint32_t link_write(int l, const void *p, uint32_t n) {
    return l == LINK_VENDOR ? tud_vendor_write(p, n) : tud_cdc_n_write(PROTO_CDC_ITF, p, n);
}
static void link_flush(int l) {
    if (l == LINK_VENDOR) tud_vendor_write_flush(); else tud_cdc_n_write_flush(PROTO_CDC_ITF);
}
static uint32_t link_read(int l, void *p, uint32_t n) {
    return l == LINK_VENDOR ? tud_vendor_read(p, n) : tud_cdc_n_read(PROTO_CDC_ITF, p, n);
}
static uint32_t link_rx_avail(int l) {
    return l == LINK_VENDOR ? tud_vendor_available() : tud_cdc_n_available(PROTO_CDC_ITF);
}
static bool link_busy(const link_t *k) { return k->tx_pos < k->tx_n || k->stream_left; }

// Queues a response: header + status + data, and `stream` more bytes produced by the read context.
static void respond(link_t *k, const proto_hdr_t *h, uint8_t status, const void *data, uint32_t n,
                    uint32_t stream) {
    proto_hdr_t r = { PROTO_SYNC_RSP, h->cmd, h->seq, 1 + n + stream };
    memcpy(k->tx, &r, sizeof r);
    k->tx[sizeof r] = status;
    if (n) memcpy(k->tx + sizeof r + 1, data, n);
    k->tx_n = sizeof r + 1 + n;
    k->tx_pos = 0;
    k->stream_left = stream;
}

static void pump(int l) {
    link_t *k = &links[l];
    bool wrote = false;
    while (k->tx_pos < k->tx_n) {
        uint32_t a = link_avail(l);
        if (!a) break;
        uint32_t n = k->tx_n - k->tx_pos;
        if (n > a) n = a;
        n = link_write(l, k->tx + k->tx_pos, n);
        if (!n) break;
        k->tx_pos += n;
        wrote = true;
    }
    while (k->tx_pos >= k->tx_n && k->stream_left) {
        uint32_t a = link_avail(l);
        if (a > sizeof scratch) a = sizeof scratch;
        if (a > k->stream_left) a = k->stream_left;
        if (a < 4) break;                      // keep min/max bins whole
        uint32_t n = capture_read_chunk(&k->rd, scratch, a);
        if (!n) { k->stream_left = 0; break; } // should not happen
        link_write(l, scratch, n);
        k->stream_left -= n;
        wrote = true;
    }
    if (wrote) link_flush(l);
}

// ---------------------------------------------------------------- commands

static int set_clock(uint32_t khz) {
    if (khz != 150000 && khz != 200000) return ST_BAD_ARG;
    if (capture_busy()) return ST_BUSY;
    awg_off();
    if (khz == 200000) { vreg_set_voltage(VREG_VOLTAGE_1_15); busy_wait_us(500); }
    if (!set_sys_clock_khz(khz, false)) return ST_BAD_ARG;
    if (khz == 150000) vreg_set_voltage(VREG_VOLTAGE_DEFAULT);
    i2c_set_baudrate(I2C_PORT, I2C_BAUD);
    capture_reset_after_clock_change();
    uart_bridge_reclock();
    return ST_OK;
}

#define NEED(T) do { if (h->len != sizeof(T)) { respond(k, h, ST_BAD_LEN, NULL, 0, 0); return; } } while (0)

static void dispatch(link_t *k, const proto_hdr_t *h, const uint8_t *p) {
    int st = ST_OK;
    switch (h->cmd) {
    case CMD_IDENT: {
        ident_t id = {0};
        id.proto_version = PROTO_VERSION;
        id.fw_version = FW_VERSION;
        id.sys_hz = clock_get_hz(clk_sys);
        id.arena_bytes = ARENA_BYTES;
        id.awg_bytes = AWG_BYTES;
        pico_unique_board_id_t uid; pico_get_unique_board_id(&uid);
        memcpy(id.serial, uid.id, 8);
        memcpy(id.la_gpio, LA_GPIO, 16);
        id.chip_rev = rp2350_chip_version();
        id.reserved[0] = hw_ok;
        respond(k, h, ST_OK, &id, sizeof id, 0);
        return;
    }
    case CMD_SET_CLOCK: NEED(set_clock_t);
        st = set_clock(((const set_clock_t *)p)->sys_khz); break;
    case CMD_CAPTURE_CONFIG: NEED(capture_config_t);
        st = capture_configure((const capture_config_t *)p); break;
    case CMD_TRIGGER: NEED(trigger_t);
        st = capture_set_trigger((const trigger_t *)p); break;
    case CMD_FRONTEND: { NEED(frontend_t);
        const frontend_t *f = (const frontend_t *)p;
        if (capture_busy()) { st = ST_BUSY; break; }
        if (f->gain[0] > 3 || f->gain[1] > 3 || f->offs_code[0] > 4095 || f->offs_code[1] > 4095) { st = ST_BAD_ARG; break; }
        bool ok = ctrl_set_gain(0, f->gain[0]) && ctrl_set_gain(1, f->gain[1]) &&
                  ctrl_set_dac(0, f->offs_code[0]) && ctrl_set_dac(1, f->offs_code[1]);
        st = ok ? ST_OK : ST_HW_ERROR;
        break;
    }
    case CMD_ARM: NEED(arm_t);
        st = capture_arm(((const arm_t *)p)->timeout_ms); break;
    case CMD_STOP:
        capture_stop(); break;
    case CMD_STATUS: {
        status_t s; capture_status(&s);
        s.awg_state = awg_state();
        respond(k, h, ST_OK, &s, sizeof s, 0);
        return;
    }
    case CMD_READ: { NEED(read_t);
        uint32_t bytes;
        st = capture_read_begin(&k->rd, (const read_t *)p, &bytes);
        if (st == ST_OK) { respond(k, h, ST_OK, NULL, 0, bytes); return; }
        break;
    }
    case CMD_AWG_LOAD:
        if (h->len < sizeof(awg_load_t)) { st = ST_BAD_LEN; break; }
        st = awg_load(((const awg_load_t *)p)->offset, p + sizeof(awg_load_t), h->len - sizeof(awg_load_t));
        break;
    case CMD_AWG_RUN: { NEED(awg_run_t);
        const awg_run_t *a = (const awg_run_t *)p;
        st = awg_run(a->length, a->div, a->enable);
        break;
    }
    case CMD_SUPPLY: { NEED(supply_t);
        const supply_t *s = (const supply_t *)p;
        st = s->level > 3 ? ST_BAD_ARG : ctrl_set_supply(s->level, s->enable) ? ST_OK : ST_HW_ERROR;
        break;
    }
    case CMD_SUPPLY_READ: {
        supply_meas_t m; ctrl_supply_read(&m);
        respond(k, h, ST_OK, &m, sizeof m, 0);
        return;
    }
    case CMD_SUPPLY_LIMIT: NEED(supply_limit_t);
        st = ctrl_set_supply_limit(((const supply_limit_t *)p)->limit_ua) ? ST_OK : ST_HW_ERROR;
        break;
    case CMD_IO: { NEED(io_t);
        const io_t *io = (const io_t *)p;
        st = ctrl_set_io(io->bank_mode, io->out_value) ? ST_OK : ST_BAD_ARG;
        break;
    }
    case CMD_VREF: {
        uint16_t mv = ctrl_vref_mv();
        respond(k, h, ST_OK, &mv, 2, 0);
        return;
    }
    case CMD_UART: { NEED(uart_t);
        const uart_t *u = (const uart_t *)p;
        st = uart_bridge_enable(u->enable, u->baud);
        break;
    }
    case CMD_CAL_READ: {
        const uint8_t *d = NULL;
        uint32_t n = calib_read(&d);
        respond(k, h, ST_OK, d, n, 0);
        return;
    }
    case CMD_CAL_WRITE:
        st = capture_busy() ? ST_BUSY : calib_write(p, h->len);
        break;
    case CMD_BOOTSEL:
        if (capture_busy()) { st = ST_BUSY; break; }
        reboot_pending = true;
        reboot_at = make_timeout_time_ms(100);
        break;
    default:
        st = ST_BAD_CMD;
    }
    respond(k, h, (uint8_t)st, NULL, 0, 0);
}

static void parse(int l) {
    link_t *k = &links[l];
    while (!link_busy(k) && link_rx_avail(l)) {
        uint32_t need = sizeof(proto_hdr_t);
        if (k->rx_n >= need) need += ((proto_hdr_t *)k->rx)->len;
        k->rx_n += link_read(l, k->rx + k->rx_n, need - k->rx_n);
        if (k->rx_n < sizeof(proto_hdr_t)) continue;
        proto_hdr_t *h = (proto_hdr_t *)k->rx;
        if (h->sync != PROTO_SYNC_CMD) {                   // resync: drop one byte
            memmove(k->rx, k->rx + 1, --k->rx_n);
            continue;
        }
        if (h->len > PROTO_MAX_PAYLOAD) {
            respond(k, h, ST_BAD_LEN, NULL, 0, 0);
            k->rx_n = 0;
            continue;
        }
        if (k->rx_n < sizeof(proto_hdr_t) + h->len) continue;
        proto_hdr_t hdr = *h;
        dispatch(k, &hdr, k->rx + sizeof(proto_hdr_t));
        k->rx_n = 0;
    }
}

// ---------------------------------------------------------------- main

int main(void) {
    hw_ok = ctrl_init();          // safe states first (supply off, outputs disabled, DAC asleep)
    capture_init();
    awg_init();
    uart_bridge_init();
    tusb_init();

    bool led = false;
    for (;;) {
        tud_task();
        for (int l = 0; l < NUM_LINKS; l++) { pump(l); parse(l); pump(l); }
        awg_task();
        ctrl_task();
        uart_bridge_task();
        bool busy = capture_busy();
        if (led != busy) { led = busy; ctrl_led(1, busy); }
        if (reboot_pending && time_reached(reboot_at) && !link_busy(&links[0]) && !link_busy(&links[1]))
            rom_reset_usb_boot_extra(-1, 0, false);
    }
}
