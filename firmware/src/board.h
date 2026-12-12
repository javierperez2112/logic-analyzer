// Pin map, I2C devices and expander bits of the instrumento board.
// Source of truth: boards/instrumento/DISENO.md. Tell the hardware thread before changing it.
#pragma once
#include <stdint.h>

// ---- GPIO --------------------------------------------------------------
#define PIN_LA_BASE      0   // GPIO 0-15: logic channels (bank L = 0-7, bank H = 8-15)
#define PIN_ADC1_BASE   16   // GPIO 16-23: ADC1 D9..D2 (GPIO16 = D9 = MSB: buses run straight on the board)
#define PIN_ADC2_BASE   24   // GPIO 24-31: ADC2 D9..D2 (GPIO24 = D9)
// The PIO reads the 8 pins with GPIO16 as bit 0, so the raw sample has its bits reversed.
// The firmware un-reverses it wherever it reads ADC data (trigger search, min/max, READ):
// the PC always gets ordinary 8-bit codes. Set to 0 if a board wires D2 to the lowest GPIO.
#define ADC_BITS_REVERSED 1
#define PIN_DAC_BASE    32   // GPIO 32-39: DAC DB0..DB7
#define PIN_DAC_CLK     40
#define PIN_TRIG1       41   // comparator CH1: high while input > THR1
#define PIN_ADC1_CLK    42
#define PIN_ADC2_CLK    43
#define PIN_I2C_SDA     44   // I2C0
#define PIN_I2C_SCL     45
#define PIN_TRIG2       46   // comparator CH2
#define PIN_VREF_MON    47   // ADC input 7: VIO/VREF through 100k/120k divider

#define VREF_DIV_NUM   220   // VREF = V_pin * 220 / 120
#define VREF_DIV_DEN   120

// Logic channel map: connector channel -> GPIO. The layout may permute lines
// inside each bank (0-7 and 8-15), never across banks. Fill in from the routed board.
static const uint8_t LA_GPIO[16] = {
    0, 1, 2, 3, 4, 5, 6, 7,
    8, 9, 10, 11, 12, 13, 14, 15,
};
#define LA_UART_TX_CH   0    // connector channel used as UART TX (bank L as output)
#define LA_UART_RX_CH   8    // connector channel used as UART RX (bank H as input)

// ---- I2C ---------------------------------------------------------------
#define I2C_PORT        i2c0
#define I2C_BAUD        400000
#define I2C_ADDR_EXP    0x20 // XL9535 (PCA9535 registers, 5 V tolerant I/O)
#define I2C_ADDR_INA    0x40 // INA226: V+ current/voltage, ALERT cuts V+ (EN node)
#define SHUNT_MOHM      200  // 0.2 ohm: 12.5 uA/LSB, ~410 mA full scale
#define VSUP_LIMIT_DEFAULT_UA 220000  // USB leaves ~200 mA for V+
#define I2C_ADDR_DAC    0x60 // MCP4728: A=OFFS1 B=OFFS2 C=THR1 D=THR2, internal 2.048 V ref

// ---- XL9535 bits (bit n of port 0 = n, port 1 = 8+n) --------------------
#define EXP_CH1_G0      0
#define EXP_CH1_G1      1
#define EXP_CH2_G0      2
#define EXP_CH2_G1      3
#define EXP_ILV_SEL     4    // 1 = ADC2 samples CH1
#define EXP_VSUP_S0     5
#define EXP_VSUP_S1     6
#define EXP_VSUP_EN     7
#define EXP_LA_DIR_L    8    // open-drain emulated, pull-up to VIO: released = A->B (input)
#define EXP_LA_OE_L_N   9    // released = disabled
#define EXP_LA_DIR_H   10
#define EXP_LA_OE_H_N  11
#define EXP_LED_STATUS 12
#define EXP_LED_CAPT   13
#define EXP_DAC_SLEEP  14    // MS9708 SLEEP, active high, 10k pull-up to 3V3A
#define EXP_VSUP_EN_RD 15    // P17 input: TLV75801 EN node (low = off by firmware or by the INA226 ALERT)

#define EXP_OPEN_DRAIN_MASK ((1u << EXP_LA_DIR_L) | (1u << EXP_LA_OE_L_N) | \
                             (1u << EXP_LA_DIR_H) | (1u << EXP_LA_OE_H_N) | \
                             (1u << EXP_DAC_SLEEP))

#define DAC_WAKE_US     4000
#define VSUP_BLANK_US   5000 // over-current alarm disabled while V+ starts (inrush) // MS9708 leaves sleep in ~3.25 ms with 100 nF on COMP2

// ---- Analog constants (nominal; the PC applies calibration) -------------
#define ADC_FULL_SCALE_MV   2000  // MS9280 2 V mode
#define MCP4728_LSB_UV      500   // 2.048 V / 4096
#define OFFS_DEFAULT_CODE   1000  // 0.5 V -> mid-scale ADC at 0 V input
#define ADC_MAX_HZ          35000000u
