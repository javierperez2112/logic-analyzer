#include "uart_bridge.h"
#include "board.h"
#include "ctrl.h"
#include "proto.h"
#include "tusb.h"
#include "hardware/pio.h"
#include "hardware/clocks.h"
#include "instr.pio.h"

#define BRIDGE_ITF 1
static PIO pio = pio2;
static uint o_tx, o_rx;
static bool on;
static uint32_t baud = 115200;

void uart_bridge_init(void) {
    pio_sm_claim(pio, 0);
    pio_sm_claim(pio, 1);
    o_tx = pio_add_program(pio, &uart_tx_program);
    o_rx = pio_add_program(pio, &uart_rx_program);
}

static float clkdiv(void) { return (float)clock_get_hz(clk_sys) / (8.0f * (float)baud); }

static void setup(void) {
    uint tx = LA_GPIO[LA_UART_TX_CH], rx = LA_GPIO[LA_UART_RX_CH];
    pio_sm_set_enabled(pio, 0, false);
    pio_sm_set_enabled(pio, 1, false);
    pio_sm_set_pins_with_mask(pio, 0, 1u << tx, 1u << tx);
    pio_sm_set_pindirs_with_mask(pio, 0, 1u << tx, 1u << tx);
    pio_gpio_init(pio, tx);
    pio_sm_config c = uart_tx_program_get_default_config(o_tx);
    sm_config_set_out_shift(&c, true, false, 32);
    sm_config_set_out_pins(&c, tx, 1);
    sm_config_set_sideset_pin_base(&c, tx);
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_TX);
    sm_config_set_clkdiv(&c, clkdiv());
    pio_sm_init(pio, 0, o_tx, &c);

    c = uart_rx_program_get_default_config(o_rx);
    sm_config_set_in_pin_base(&c, rx);
    sm_config_set_jmp_pin(&c, rx);
    sm_config_set_in_shift(&c, true, false, 32);
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_RX);
    sm_config_set_clkdiv(&c, clkdiv());
    pio_sm_init(pio, 1, o_rx, &c);
    pio_sm_set_enabled(pio, 0, true);
    pio_sm_set_enabled(pio, 1, true);
}

int uart_bridge_enable(bool en, uint32_t b) {
    if (b) baud = b;
    if (baud < 300 || baud > 3000000) return ST_BAD_ARG;
    if (en) {
        const uint8_t mode[2] = { IO_OUTPUT, IO_INPUT };     // bank L drives TX, bank H reads RX
        if (!ctrl_set_io(mode, 0xFFFF)) return ST_HW_ERROR;  // idle high
        setup();
    } else if (on) {
        pio_sm_set_enabled(pio, 0, false);
        pio_sm_set_enabled(pio, 1, false);
        gpio_init(LA_GPIO[LA_UART_TX_CH]);                   // back to SIO
        const uint8_t mode[2] = { IO_INPUT, IO_INPUT };
        ctrl_set_io(mode, 0);
    }
    on = en;
    return ST_OK;
}

void uart_bridge_set_baud(uint32_t b) { if (b >= 300 && b <= 3000000) { baud = b; if (on) setup(); } }
void uart_bridge_reclock(void) { if (on) setup(); }

void uart_bridge_task(void) {
    if (!on || !tud_cdc_n_connected(BRIDGE_ITF)) {
        if (on) while (!pio_sm_is_rx_fifo_empty(pio, 1)) (void)pio_sm_get(pio, 1);
        return;
    }
    while (tud_cdc_n_available(BRIDGE_ITF) && !pio_sm_is_tx_fifo_full(pio, 0)) {
        uint8_t c; tud_cdc_n_read(BRIDGE_ITF, &c, 1);
        pio_sm_put(pio, 0, c);
    }
    bool wrote = false;
    while (!pio_sm_is_rx_fifo_empty(pio, 1) && tud_cdc_n_write_available(BRIDGE_ITF)) {
        uint8_t c = (uint8_t)(pio_sm_get(pio, 1) >> 24);
        tud_cdc_n_write(BRIDGE_ITF, &c, 1);
        wrote = true;
    }
    if (wrote) tud_cdc_n_write_flush(BRIDGE_ITF);
}

void tud_cdc_line_coding_cb(uint8_t itf, cdc_line_coding_t const *lc) {
    if (itf == BRIDGE_ITF) uart_bridge_set_baud(lc->bit_rate);
}
