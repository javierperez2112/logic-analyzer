// Calibration blob in the last flash sector. The PC owns its format.
#pragma once
#include <stdint.h>
int      calib_write(const uint8_t *data, uint32_t n);    // ST_*
uint32_t calib_read(const uint8_t **data);               // length, 0 if empty/invalid
