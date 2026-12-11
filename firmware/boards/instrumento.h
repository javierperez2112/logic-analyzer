// Board definition for the "instrumento" board (RP2350B, QFN-80).
#ifndef _BOARDS_INSTRUMENTO_H
#define _BOARDS_INSTRUMENTO_H

pico_board_cmake_set(PICO_PLATFORM, rp2350)

#define INSTRUMENTO_BOARD
#define PICO_RP2350A 0                  // RP2350B: 48 GPIO
#define PICO_RP2350_A2_SUPPORTED 0      // A3/A4 stepping only (erratum E9)

// No default UART/I2C/SPI/LED: every GPIO is assigned in src/board.h.
#define PICO_BOOT_STAGE2_CHOOSE_W25Q080 1
#define PICO_FLASH_SPI_CLKDIV 2
pico_board_cmake_set_default(PICO_FLASH_SIZE_BYTES, (2 * 1024 * 1024))
#define PICO_FLASH_SIZE_BYTES (2 * 1024 * 1024)   // P25Q16H (max 104 MHz: clkdiv 2 at <= 200 MHz)
#define PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64      // ABM8-272 12 MHz crystal
#define PICO_SMPS_MODE_PIN_NOT_PRESENT 1

#endif
