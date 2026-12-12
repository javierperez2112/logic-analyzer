// Host <-> instrument protocol. Shared contract with software/instrumento/protocol.py
// (a test there parses this file: keep the "#define NAME value" form).
// All integers little-endian, structs packed.
//
// Frame:  hdr (8 bytes) + payload (len bytes)
//   host -> device: sync = PROTO_SYNC_CMD
//   device -> host: sync = PROTO_SYNC_RSP, same cmd and seq; payload[0] = status,
//                   then the command's response data.
#pragma once
#include <stdint.h>

#define PROTO_VERSION        1
#define PROTO_SYNC_CMD       0xA5
#define PROTO_SYNC_RSP       0x5A
#define PROTO_MAX_PAYLOAD    4104   // largest host -> device payload (AWG_LOAD: 8 + 4096)

// ---- commands ------------------------------------------------------------
#define CMD_IDENT            0x01   // -> ident_t
#define CMD_SET_CLOCK        0x02   // set_clock_t (only when idle)
#define CMD_CAPTURE_CONFIG   0x10   // capture_config_t
#define CMD_TRIGGER          0x11   // trigger_t
#define CMD_FRONTEND         0x12   // frontend_t
#define CMD_ARM              0x20   // arm_t
#define CMD_STOP             0x21
#define CMD_STATUS           0x22   // -> status_t
#define CMD_READ             0x23   // read_t -> raw data
#define CMD_AWG_LOAD         0x30   // awg_load_t + bytes
#define CMD_AWG_RUN          0x31   // awg_run_t
#define CMD_SUPPLY           0x40   // supply_t
#define CMD_IO               0x41   // io_t
#define CMD_VREF             0x42   // -> u16 mV
#define CMD_UART             0x43   // uart_t
#define CMD_SUPPLY_READ      0x44   // -> supply_meas_t
#define CMD_SUPPLY_LIMIT     0x45   // supply_limit_t (current trip level)
#define CMD_CAL_READ         0x50   // -> blob
#define CMD_CAL_WRITE        0x51   // blob
#define CMD_BOOTSEL          0x7F

// ---- status codes --------------------------------------------------------
#define ST_OK                0
#define ST_BAD_CMD           1
#define ST_BAD_LEN           2
#define ST_BAD_ARG           3
#define ST_BUSY              4
#define ST_NO_MEM            5
#define ST_NOT_READY         6
#define ST_HW_ERROR          7

// ---- streams ---------------------------------------------------------------
// ADC streams (CH1, CH2) are always delivered as ordinary 8-bit codes (D9 = MSB), whatever the
// GPIO order on the board.
#define STREAM_LA            0
#define STREAM_CH1           1      // ADC1
#define STREAM_CH2           2      // ADC2 (CH1 delayed half a period when interleaved)
#define NUM_STREAMS          3

#define TRIG_NONE            0      // trigger as soon as the pre-trigger is full
#define TRIG_LA_EDGE         1
#define TRIG_LA_PATTERN      2      // pattern entered (software poll, ~20-50 MHz)
#define TRIG_CH1             3      // analog comparator
#define TRIG_CH2             4

#define EDGE_RISING          0
#define EDGE_FALLING         1

#define CAP_IDLE             0
#define CAP_PRETRIG          1
#define CAP_WAIT_TRIG        2
#define CAP_POST             3
#define CAP_DONE             4
#define CAP_ERROR            5

#define AWG_OFF              0
#define AWG_WAKING           1
#define AWG_RUNNING          2

#define READ_RAW             0
#define READ_MINMAX          1      // ADC: min,max per bin. LA: AND,OR per bin.

// Logic capture modes.
// RAW: every sample (LA stream = samples, 1 or 2 bytes each).
// RLE: only changes, 16 channels, no ADC at the same time. The LA stream is then a list of
//      uint32 records: bits 0-15 = channel value (GPIO order), bits 16-31 = run length - 1.
//      Consecutive records may repeat a value (runs longer than 65536 samples).
//      la_samples = longest window in samples; length/trig_index of the stream count records
//      (trig_index = the record that starts at the trigger sample).
#define LA_MODE_RAW          0
#define LA_MODE_RLE          1
#define RLE_RING_BYTES       32768  // raw ring feeding the encoder

#define IO_INPUT             0
#define IO_OUTPUT            1
#define IO_OFF               2      // translator disabled (high impedance)

#define CAL_BLOB_MAX         2048

typedef struct __attribute__((packed)) {
    uint8_t  sync, cmd;
    uint16_t seq;
    uint32_t len;
} proto_hdr_t;

typedef struct __attribute__((packed)) {
    uint16_t proto_version;
    uint16_t fw_version;          // major << 8 | minor
    uint32_t sys_hz;
    uint32_t arena_bytes;         // capture memory shared by all streams
    uint32_t awg_bytes;
    uint8_t  serial[8];
    uint8_t  la_gpio[16];         // connector channel -> GPIO
    uint8_t  chip_rev;            // RP2350 stepping (2 = A2, 3 = A3, 4 = A4)
    uint8_t  reserved[3];
} ident_t;

typedef struct __attribute__((packed)) {
    uint32_t sys_khz;             // 150000 (in spec) or 200000 (overclock)
} set_clock_t;

typedef struct __attribute__((packed)) {
    uint32_t la_samples;          // 0 = logic off; multiple of 4, >= 1024
    uint32_t la_div;              // sys cycles per logic sample (>= 1)
    uint8_t  la_channels;         // 8 (bank L) or 16
    uint8_t  adc_mask;            // bit0 = ADC1, bit1 = ADC2
    uint8_t  interleave;          // 1: ADC2 samples CH1 half a period after ADC1
    uint8_t  adc_period;          // PIO cycles per ADC sample, 4..16
    uint32_t adc_samples;         // per ADC; multiple of 4, >= 1024
    uint32_t adc_div;             // PIO clock divider (integer, >= 1)
    uint8_t  adc_phase;           // cycle inside the period where the data is read; 0xFF = default
    uint8_t  pretrig_pct;         // 0..100 % of each stream before the trigger
    uint8_t  la_mode;             // LA_MODE_*
    uint8_t  reserved;
} capture_config_t;

typedef struct __attribute__((packed)) {
    uint8_t  type;                // TRIG_*
    uint8_t  edge;                // EDGE_*
    uint8_t  channel;             // connector channel for TRIG_LA_EDGE
    uint8_t  reserved;
    uint16_t mask, value;         // connector order, TRIG_LA_PATTERN
    uint16_t level;               // ADC code (0..255) for TRIG_CH1/2; firmware sets THRx
    uint16_t reserved2;
} trigger_t;

typedef struct __attribute__((packed)) {
    uint8_t  gain[2];             // 0: +-20 V, 1: +-10 V, 2: +-5 V, 3: +-2 V
    uint16_t offs_code[2];        // MCP4728 code for OFFS1/OFFS2 (0.5 mV/LSB)
} frontend_t;

typedef struct __attribute__((packed)) {
    uint32_t timeout_ms;          // 0 = wait for the trigger forever; else force it (auto mode)
} arm_t;

typedef struct __attribute__((packed)) {
    uint32_t length;              // valid samples in the buffer
    int32_t  trig_index;          // trigger position, 0 = oldest sample (may be < 0 or >= length)
    uint16_t trig_frac;           // + trig_frac / 65536 of a sample
    uint16_t reserved;
    uint32_t period_cycles;       // sys cycles per sample
} stream_info_t;

typedef struct __attribute__((packed)) {
    uint8_t  state;               // CAP_*
    uint8_t  forced;              // 1 = trigger forced by timeout / TRIG_NONE
    uint8_t  awg_state;           // AWG_*
    uint8_t  stream_mask;         // streams in the last capture
    uint8_t  overrun;             // bit per stream: DMA fell behind, samples were lost
    uint8_t  trig_refined;        // 1 = trigger located exactly in the data
    uint8_t  reserved[2];
    uint32_t sys_hz;
    stream_info_t stream[NUM_STREAMS];
} status_t;

typedef struct __attribute__((packed)) {
    uint8_t  stream;
    uint8_t  mode;                // READ_*
    uint16_t reserved;
    uint32_t offset;              // samples from the oldest
    uint32_t count;               // samples (RAW) or bins (MINMAX)
    uint32_t step;                // samples per bin (MINMAX)
} read_t;

typedef struct __attribute__((packed)) {
    uint32_t offset;              // bytes into the waveform buffer
    uint32_t reserved;
    // followed by up to 4096 bytes
} awg_load_t;

typedef struct __attribute__((packed)) {
    uint32_t length;              // bytes (= samples), multiple of 4
    uint32_t div;                 // rate = sys_hz / (2 * div)
    uint8_t  enable;
    uint8_t  reserved[3];
} awg_run_t;

typedef struct __attribute__((packed)) {
    uint8_t  level;               // 0: 1.8 V, 1: 2.5 V, 2: 3.3 V, 3: 4.0 V
    uint8_t  enable;
} supply_t;

typedef struct __attribute__((packed)) {
    uint16_t bus_mv;              // V+ at the connector side of the shunt
    uint16_t reserved;
    int32_t  current_ua;          // one 140 us conversion; the PC averages
    uint8_t  enabled;
    uint8_t  tripped;             // 1 = cut by the over-current alarm (until re-enabled)
    uint8_t  sensor_ok;
    uint8_t  reserved2;
} supply_meas_t;

typedef struct __attribute__((packed)) {
    uint32_t limit_ua;            // trip level; 0 = maximum (~410 mA). Default after reset: 220 mA
} supply_limit_t;

typedef struct __attribute__((packed)) {
    uint8_t  bank_mode[2];        // IO_* for bank L (ch 0-7) and bank H (ch 8-15)
    uint16_t out_value;           // connector order, for banks in IO_OUTPUT
} io_t;

typedef struct __attribute__((packed)) {
    uint32_t baud;                // TX = connector LA0, RX = LA8
    uint8_t  enable;
    uint8_t  reserved[3];
} uart_t;
