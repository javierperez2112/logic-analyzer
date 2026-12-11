// Slow control: I/O expander, offset/threshold DAC, supply, logic I/O direction, VREF monitor.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pico/types.h"
#include "proto.h"

bool ctrl_init(void);                         // false if an I2C device does not answer
bool ctrl_exp_set(uint32_t bit, bool value);  // open-drain bits: true = released (pulled up)
bool ctrl_set_gain(uint ch, uint gain);       // ch 0/1, gain 0..3
bool ctrl_set_interleave(bool on);
bool ctrl_set_dac(uint idx, uint16_t code);   // MCP4728 channel 0..3, 12-bit
bool ctrl_set_supply(uint level, bool enable);
bool ctrl_set_supply_limit(uint32_t limit_ua);
void ctrl_supply_read(supply_meas_t *m);
void ctrl_task(void);                         // main loop: trip detection, alarm re-arm
bool ctrl_set_io(const uint8_t mode[2], uint16_t out_value);
bool ctrl_led(uint which, bool on);
bool ctrl_dac_sleep(bool sleep);
uint16_t ctrl_vref_mv(void);
uint16_t ctrl_la_to_gpio_mask(uint16_t connector_mask);
uint8_t ctrl_bank_mode(uint bank);
