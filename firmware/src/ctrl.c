#include <string.h>
#include "ctrl.h"
#include "board.h"
#include "proto.h"
#include "pico/stdlib.h"
#include "hardware/i2c.h"
#include "hardware/adc.h"

// XL9535 / PCA9535 registers
#define REG_OUT0 0x02
#define REG_CFG0 0x06

// Shadow registers. Bits in EXP_OPEN_DRAIN_MASK are open-drain emulated:
// output register always 0, "high" = configured as input (released, pulled up).
static uint16_t exp_out = 0;          // push-pull bits are 0 after reset (safe states)
static uint16_t exp_cfg = 0xFFFF;     // power-up: all inputs
static uint8_t  bank_mode[2] = { IO_OFF, IO_OFF };

static bool exp_write16(uint8_t reg, uint16_t v) {
    uint8_t b[3] = { reg, (uint8_t)v, (uint8_t)(v >> 8) };
    return i2c_write_timeout_us(I2C_PORT, I2C_ADDR_EXP, b, 3, false, 2000) == 3;
}

static bool exp_flush(void) {
    return exp_write16(REG_OUT0, exp_out) && exp_write16(REG_CFG0, exp_cfg);
}

bool ctrl_exp_set(uint32_t bit, bool value) {
    uint16_t m = (uint16_t)(1u << bit);
    if (EXP_OPEN_DRAIN_MASK & m) {
        exp_out &= ~m;
        if (value) exp_cfg |= m; else exp_cfg &= ~m;
    } else {
        exp_cfg &= ~m;
        if (value) exp_out |= m; else exp_out &= ~m;
    }
    return exp_flush();
}

static bool exp_set_bits(uint16_t mask, uint16_t value) {
    // push-pull bits only
    exp_out = (exp_out & ~mask) | (value & mask);
    exp_cfg &= ~mask;
    return exp_flush();
}

bool ctrl_set_gain(uint ch, uint gain) {
    if (ch > 1 || gain > 3) return false;
    uint b0 = ch ? EXP_CH2_G0 : EXP_CH1_G0;
    return exp_set_bits((uint16_t)(3u << b0), (uint16_t)(gain << b0));
}

bool ctrl_set_interleave(bool on) {
    return exp_set_bits(1u << EXP_ILV_SEL, on ? 1u << EXP_ILV_SEL : 0);
}

// ---- INA226 ---------------------------------------------------------------
#define INA_CONFIG   0x00
#define INA_SHUNT    0x01   // 2.5 uV/LSB
#define INA_BUS      0x02   // 1.25 mV/LSB
#define INA_MASK     0x06
#define INA_LIMIT    0x07
#define INA_MASK_SOL 0x8000 // shunt over-voltage
#define INA_MASK_LEN 0x0001 // latch
// shunt 140 us, bus 1.1 ms, no averaging, continuous: fastest alarm
#define INA_CFG      (0x4000 | (4u << 6) | (0u << 3) | 7u)

static bool ina_ok, vsup_on, vsup_tripped, vsup_blank;
static uint32_t limit_ua = VSUP_LIMIT_DEFAULT_UA;
static absolute_time_t blank_until;

static bool ina_write(uint8_t reg, uint16_t v) {
    uint8_t b[3] = { reg, (uint8_t)(v >> 8), (uint8_t)v };
    return i2c_write_timeout_us(I2C_PORT, I2C_ADDR_INA, b, 3, false, 2000) == 3;
}

static bool ina_read(uint8_t reg, uint16_t *v) {
    uint8_t b[2];
    if (i2c_write_timeout_us(I2C_PORT, I2C_ADDR_INA, &reg, 1, true, 2000) != 1) return false;
    if (i2c_read_timeout_us(I2C_PORT, I2C_ADDR_INA, b, 2, false, 2000) != 2) return false;
    *v = (uint16_t)(b[0] << 8 | b[1]);
    return true;
}

static uint16_t limit_code(void) {
    // shunt LSB = 2.5 uV -> 12.5 uA with 0.2 ohm (load current gives a positive shunt voltage: SOL)
    uint64_t lsb_na = 2500000u / SHUNT_MOHM;                  // 12500
    uint64_t c = limit_ua ? (uint64_t)limit_ua * 1000u / lsb_na : 0x7FFF;
    return (uint16_t)(c > 0x7FFF ? 0x7FFF : c);
}

static void ina_arm(bool on) {
    uint16_t dummy;
    ina_read(INA_MASK, &dummy);                               // clears a latched alarm
    ina_write(INA_LIMIT, limit_code());
    ina_write(INA_MASK, on ? (INA_MASK_SOL | INA_MASK_LEN) : 0);
}

bool ctrl_set_supply_limit(uint32_t ua) {
    limit_ua = ua;
    if (!ina_ok) return ua == 0;
    if (!vsup_blank) ina_write(INA_LIMIT, limit_code());
    return true;
}

bool ctrl_set_supply(uint level, bool enable) {
    if (level > 3) return false;
    uint16_t mask = (1u << EXP_VSUP_S0) | (1u << EXP_VSUP_S1) | (1u << EXP_VSUP_EN);
    uint16_t v = (uint16_t)(((level & 1) << EXP_VSUP_S0) | ((level >> 1) << EXP_VSUP_S1));
    if (!enable) {                                            // select level while off
        vsup_on = false;
        return exp_set_bits(mask, v);
    }
    if (!exp_set_bits(mask & ~(1u << EXP_VSUP_EN), v)) return false;
    // alarm off while the load capacitors charge, then armed by ctrl_task
    if (ina_ok) ina_arm(false);
    vsup_tripped = false;
    vsup_blank = true;
    blank_until = make_timeout_time_us(VSUP_BLANK_US);
    vsup_on = true;
    return exp_set_bits(mask, v | (1u << EXP_VSUP_EN));
}

static bool exp_read_in(uint16_t *v) {
    uint8_t reg = 0x00, b[2];
    if (i2c_write_timeout_us(I2C_PORT, I2C_ADDR_EXP, &reg, 1, true, 2000) != 1) return false;
    if (i2c_read_timeout_us(I2C_PORT, I2C_ADDR_EXP, b, 2, false, 2000) != 2) return false;
    *v = (uint16_t)(b[0] | b[1] << 8);
    return true;
}

void ctrl_task(void) {
    static absolute_time_t next;
    if (!vsup_on || !time_reached(next)) return;
    next = make_timeout_time_ms(20);
    if (vsup_blank && time_reached(blank_until)) {
        vsup_blank = false;
        if (ina_ok) ina_arm(true);
    }
    uint16_t in;
    if (!vsup_blank && exp_read_in(&in) && !(in & (1u << EXP_VSUP_EN_RD))) {
        // the INA226 pulled EN low: keep it off and report
        vsup_tripped = true;
        vsup_on = false;
        exp_set_bits(1u << EXP_VSUP_EN, 0);
        if (ina_ok) ina_arm(false);
    }
}

void ctrl_supply_read(supply_meas_t *m) {
    memset(m, 0, sizeof *m);
    m->enabled = vsup_on;
    m->tripped = vsup_tripped;
    m->sensor_ok = ina_ok;
    uint16_t sh, bus;
    if (ina_ok && ina_read(INA_SHUNT, &sh) && ina_read(INA_BUS, &bus)) {
        m->current_ua = (int32_t)(int16_t)sh * 2500 / SHUNT_MOHM;
        m->bus_mv = (uint16_t)((uint32_t)bus * 125 / 100);
    }
}

bool ctrl_led(uint which, bool on) {
    uint b = which ? EXP_LED_CAPT : EXP_LED_STATUS;
    return exp_set_bits(1u << b, on ? 1u << b : 0);
}

bool ctrl_dac_sleep(bool sleep) { return ctrl_exp_set(EXP_DAC_SLEEP, sleep); }

bool ctrl_set_dac(uint idx, uint16_t code) {
    if (idx > 3 || code > 4095) return false;
    // Multi-write, UDAC = 0 (LDAC tied low anyway); VREF = internal, PD = 00, gain x1
    uint8_t b[3] = { (uint8_t)(0x40 | (idx << 1)), (uint8_t)(0x80 | (code >> 8)), (uint8_t)code };
    return i2c_write_timeout_us(I2C_PORT, I2C_ADDR_DAC, b, 3, false, 2000) == 3;
}

uint16_t ctrl_la_to_gpio_mask(uint16_t m) {
    uint16_t g = 0;
    for (uint i = 0; i < 16; i++)
        if (m & (1u << i)) g |= (uint16_t)(1u << (LA_GPIO[i] - PIN_LA_BASE));
    return g;
}

uint8_t ctrl_bank_mode(uint bank) { return bank_mode[bank & 1]; }

bool ctrl_set_io(const uint8_t mode[2], uint16_t out_value) {
    uint16_t gv = ctrl_la_to_gpio_mask(out_value);
    for (uint bank = 0; bank < 2; bank++) {
        if (mode[bank] > IO_OFF) return false;
        uint dir = bank ? EXP_LA_DIR_H : EXP_LA_DIR_L, oe = bank ? EXP_LA_OE_H_N : EXP_LA_OE_L_N;
        uint base = PIN_LA_BASE + 8 * bank;
        // 1. disable the translator so nothing fights while turning around
        if (!ctrl_exp_set(oe, true)) return false;
        if (mode[bank] == IO_OUTPUT) {
            // 2. MCU drives first (220 ohm in series limits any overlap), then B->A
            for (uint i = 0; i < 8; i++) {
                uint p = base + i;
                gpio_put(p, (gv >> (p - PIN_LA_BASE)) & 1);
                gpio_set_dir(p, GPIO_OUT);
            }
            if (!ctrl_exp_set(dir, false)) return false;
        } else {
            if (!ctrl_exp_set(dir, true)) return false;      // A->B: connector to MCU
            for (uint i = 0; i < 8; i++) gpio_set_dir(base + i, GPIO_IN);
        }
        // 3. enable
        if (mode[bank] != IO_OFF && !ctrl_exp_set(oe, false)) return false;
        bank_mode[bank] = mode[bank];
    }
    return true;
}

uint16_t ctrl_vref_mv(void) {
    adc_select_input(PIN_VREF_MON - 40);
    uint32_t acc = 0;
    for (int i = 0; i < 64; i++) acc += adc_read();
    // 12-bit, 3.3 V reference (nominal; the PC can calibrate)
    return (uint16_t)((acc * 3300u / 64u / 4095u) * VREF_DIV_NUM / VREF_DIV_DEN);
}

bool ctrl_init(void) {
    i2c_init(I2C_PORT, I2C_BAUD);
    gpio_set_function(PIN_I2C_SDA, GPIO_FUNC_I2C);
    gpio_set_function(PIN_I2C_SCL, GPIO_FUNC_I2C);

    // logic lines: SIO inputs (also clears pad isolation); PIO reads them regardless of function
    for (uint p = PIN_LA_BASE; p < PIN_LA_BASE + 16; p++) { gpio_init(p); gpio_disable_pulls(p); }
    for (uint p = PIN_ADC1_BASE; p < PIN_ADC2_BASE + 8; p++) { gpio_init(p); gpio_disable_pulls(p); }
    gpio_init(PIN_TRIG1); gpio_init(PIN_TRIG2);

    adc_init();
    adc_gpio_init(PIN_VREF_MON);

    // Safe state: gains x1 (+-20 V), no interleave, supply off, translators off, DAC asleep.
    exp_out = 0;
    exp_cfg = EXP_OPEN_DRAIN_MASK | (1u << 15);   // open-drain bits released, P17 input
    bool ok = exp_flush();
    uint16_t id;
    ina_ok = ina_write(INA_CONFIG, INA_CFG) && ina_read(0xFE, &id) && id == 0x5449;
    if (ina_ok) ina_arm(false);
    ok &= ina_ok;
    ok &= ctrl_set_dac(0, OFFS_DEFAULT_CODE);
    ok &= ctrl_set_dac(1, OFFS_DEFAULT_CODE);
    ok &= ctrl_set_dac(2, 2048);
    ok &= ctrl_set_dac(3, 2048);
    const uint8_t in[2] = { IO_INPUT, IO_INPUT };
    ok &= ctrl_set_io(in, 0);
    ctrl_led(0, true);
    return ok;
}
