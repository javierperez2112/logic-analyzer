#include <string.h>
#include "calib.h"
#include "proto.h"
#include "pico/flash.h"
#include "hardware/flash.h"
#include "hardware/regs/addressmap.h"

#define CAL_OFFSET (PICO_FLASH_SIZE_BYTES - FLASH_SECTOR_SIZE)
#define CAL_MAGIC  0x4C414331u   // "1CAL"

typedef struct { uint32_t magic, len, sum, reserved; } cal_hdr_t;

static uint32_t checksum(const uint8_t *d, uint32_t n) {
    uint32_t s = 0x12345678u;
    for (uint32_t i = 0; i < n; i++) s = (s << 5 | s >> 27) ^ d[i];
    return s;
}

static uint8_t page[sizeof(cal_hdr_t) + CAL_BLOB_MAX];

static void do_write(void *param) {
    uint32_t n = *(uint32_t *)param;
    flash_range_erase(CAL_OFFSET, FLASH_SECTOR_SIZE);
    flash_range_program(CAL_OFFSET, page, (n + FLASH_PAGE_SIZE - 1) / FLASH_PAGE_SIZE * FLASH_PAGE_SIZE);
}

int calib_write(const uint8_t *data, uint32_t n) {
    if (n > CAL_BLOB_MAX) return ST_BAD_LEN;
    memset(page, 0xFF, sizeof page);
    cal_hdr_t h = { CAL_MAGIC, n, checksum(data, n), 0 };
    memcpy(page, &h, sizeof h);
    memcpy(page + sizeof h, data, n);
    uint32_t total = sizeof h + n;
    return flash_safe_execute(do_write, &total, 500) == PICO_OK ? ST_OK : ST_HW_ERROR;
}

uint32_t calib_read(const uint8_t **data) {
    const cal_hdr_t *h = (const cal_hdr_t *)(XIP_BASE + CAL_OFFSET);
    const uint8_t *d = (const uint8_t *)(h + 1);
    if (h->magic != CAL_MAGIC || h->len > CAL_BLOB_MAX || checksum(d, h->len) != h->sum) return 0;
    *data = d;
    return h->len;
}
