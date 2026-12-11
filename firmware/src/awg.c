#include <string.h>
#include "awg.h"
#include "board.h"
#include "ctrl.h"
#include "proto.h"
#include "pico/stdlib.h"
#include "hardware/pio.h"
#include "hardware/dma.h"
#include "instr.pio.h"

#define SM_AWG 2

static uint8_t buf[AWG_BYTES] __attribute__((aligned(4)));
static volatile uint32_t buf_ptr;
static int dch, cch;
static uint off;
static uint8_t st = AWG_OFF;
static absolute_time_t ready_at;

static void hw_stop(void) {
    pio_sm_set_enabled(pio1, SM_AWG, false);
    dma_channel_abort(cch);
    dma_channel_abort(dch);
    pio_sm_clear_fifos(pio1, SM_AWG);
}

void awg_init(void) {
    pio_sm_claim(pio1, SM_AWG);
    off = pio_add_program(pio1, &awg_program);
    for (uint p = PIN_DAC_BASE; p <= PIN_DAC_CLK; p++) pio_gpio_init(pio1, p);
    uint64_t m = ((1ull << 9) - 1) << PIN_DAC_BASE;                 // DB0..DB7 + CLK
    pio_sm_set_pins_with_mask64(pio1, SM_AWG, 0x80ull << PIN_DAC_BASE, m);  // mid-scale, clock low
    pio_sm_set_pindirs_with_mask64(pio1, SM_AWG, m, m);
    memset(buf, 0x80, sizeof buf);
    dch = dma_claim_unused_channel(true);
    cch = dma_claim_unused_channel(true);
    ctrl_dac_sleep(true);
}

int awg_load(uint32_t offset, const uint8_t *data, uint32_t n) {
    if (offset > AWG_BYTES || n > AWG_BYTES - offset) return ST_BAD_ARG;
    memcpy(buf + offset, data, n);
    return ST_OK;
}

void awg_off(void) {
    ctrl_dac_sleep(true);
    hw_stop();
    st = AWG_OFF;
}

int awg_run(uint32_t length, uint32_t div, bool enable) {
    if (!enable) { awg_off(); return ST_OK; }
    if (!length || length % 4 || length > AWG_BYTES || div < 1 || div > 65535) return ST_BAD_ARG;
    hw_stop();

    pio_sm_config c = awg_program_get_default_config(off);
    sm_config_set_out_pins(&c, PIN_DAC_BASE, 8);
    sm_config_set_sideset_pin_base(&c, PIN_DAC_CLK);
    sm_config_set_out_shift(&c, true, true, 32);
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_TX);
    sm_config_set_clkdiv_int_frac8(&c, div, 0);
    pio_sm_init(pio1, SM_AWG, off, &c);

    buf_ptr = (uint32_t)buf;
    dma_channel_config d = dma_channel_get_default_config(dch);
    channel_config_set_transfer_data_size(&d, DMA_SIZE_32);
    channel_config_set_read_increment(&d, true);
    channel_config_set_write_increment(&d, false);
    channel_config_set_dreq(&d, pio_get_dreq(pio1, SM_AWG, true));
    channel_config_set_chain_to(&d, cch);
    dma_channel_configure(dch, &d, &pio1->txf[SM_AWG], buf, length / 4, false);
    dma_channel_config k = dma_channel_get_default_config(cch);
    channel_config_set_transfer_data_size(&k, DMA_SIZE_32);
    channel_config_set_read_increment(&k, false);
    channel_config_set_write_increment(&k, false);
    dma_channel_configure(cch, &k, &dma_hw->ch[dch].al3_read_addr_trig, &buf_ptr, 1, false);

    dma_channel_start(dch);
    pio_sm_set_enabled(pio1, SM_AWG, true);
    if (st == AWG_OFF) {
        // wake the DAC only once it is clocked with valid data
        ctrl_dac_sleep(false);
        ready_at = make_timeout_time_us(DAC_WAKE_US);
        st = AWG_WAKING;
    }
    return ST_OK;
}

void awg_task(void) {
    if (st == AWG_WAKING && time_reached(ready_at)) st = AWG_RUNNING;
}

uint8_t awg_state(void) { return st; }
