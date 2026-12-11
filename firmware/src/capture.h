// Logic + ADC capture engine (PIO + DMA rings, trigger handled on core 1).
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pico/types.h"
#include "proto.h"

#define ARENA_BYTES   (440u * 1024u)

void     capture_init(void);                         // claims PIO SMs, DMA, launches core 1
int      capture_configure(const capture_config_t *c);  // ST_*; only when idle
int      capture_set_trigger(const trigger_t *t);
int      capture_arm(uint32_t timeout_ms);
void     capture_stop(void);
bool     capture_busy(void);
void     capture_status(status_t *st);
void     capture_reset_after_clock_change(void);

// Streaming read of a finished capture.
typedef struct {
    uint8_t  stream, mode;
    uint32_t next, end;      // samples (RAW) or bins (MINMAX) still to produce
    uint32_t step;
} read_ctx_t;
int      capture_read_begin(read_ctx_t *r, const read_t *req, uint32_t *bytes_out);
uint32_t capture_read_chunk(read_ctx_t *r, uint8_t *dst, uint32_t max_bytes);
