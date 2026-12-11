// Waveform generator: MS9708 DAC driven by PIO1 SM2 from a looping DMA ring.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pico/types.h"

#define AWG_BYTES (16u * 1024u)

void    awg_init(void);
int     awg_load(uint32_t offset, const uint8_t *data, uint32_t n);   // ST_*
int     awg_run(uint32_t length, uint32_t div, bool enable);          // ST_*
void    awg_task(void);                                               // call from the main loop
uint8_t awg_state(void);                                              // AWG_*
void    awg_off(void);
