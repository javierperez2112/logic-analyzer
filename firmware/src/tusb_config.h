#pragma once
#define CFG_TUSB_RHPORT0_MODE      OPT_MODE_DEVICE
#define CFG_TUD_ENABLED            1
#define CFG_TUD_ENDPOINT0_SIZE     64
#define CFG_TUD_CDC                2   // 0: protocol (MATLAB, serial), 1: UART bridge
#define CFG_TUD_VENDOR             1   // protocol over WinUSB (main link)
#define CFG_TUD_CDC_RX_BUFSIZE     1024
#define CFG_TUD_CDC_TX_BUFSIZE     4096
#define CFG_TUD_CDC_EP_BUFSIZE     64
#define CFG_TUD_VENDOR_RX_BUFSIZE  1024
#define CFG_TUD_VENDOR_TX_BUFSIZE  4096
#define CFG_TUD_VENDOR_EPSIZE      64
