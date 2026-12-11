// UART bridge on the logic connector: TX = channel LA_UART_TX_CH, RX = LA_UART_RX_CH (PIO2).
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pico/types.h"

void uart_bridge_init(void);
int  uart_bridge_enable(bool on, uint32_t baud);   // ST_*
void uart_bridge_set_baud(uint32_t baud);
void uart_bridge_task(void);                       // moves bytes to/from CDC 1
void uart_bridge_reclock(void);                    // after a sys clock change
