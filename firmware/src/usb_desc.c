// Composite device: CDC 0 (protocol), CDC 1 (UART bridge), vendor (protocol, WinUSB).
#include <string.h>
#include "tusb.h"
#include "pico/unique_id.h"

// pid.codes test VID/PID: request a real PID (pid.codes or Raspberry Pi) before release.
#define USB_VID 0x1209
#define USB_PID 0x0001
#define VENDOR_REQUEST_MICROSOFT 1

enum { ITF_CDC0 = 0, ITF_CDC0_DATA, ITF_CDC1, ITF_CDC1_DATA, ITF_VENDOR, ITF_TOTAL };
enum { STR_LANG, STR_MANUF, STR_PRODUCT, STR_SERIAL, STR_CDC0, STR_CDC1, STR_VENDOR };

static const tusb_desc_device_t desc_device = {
    .bLength = sizeof(tusb_desc_device_t), .bDescriptorType = TUSB_DESC_DEVICE,
    .bcdUSB = 0x0210,                 // 2.1: BOS descriptor (WinUSB without .inf)
    .bDeviceClass = TUSB_CLASS_MISC, .bDeviceSubClass = MISC_SUBCLASS_COMMON,
    .bDeviceProtocol = MISC_PROTOCOL_IAD, .bMaxPacketSize0 = CFG_TUD_ENDPOINT0_SIZE,
    .idVendor = USB_VID, .idProduct = USB_PID, .bcdDevice = 0x0100,
    .iManufacturer = STR_MANUF, .iProduct = STR_PRODUCT, .iSerialNumber = STR_SERIAL,
    .bNumConfigurations = 1,
};
uint8_t const *tud_descriptor_device_cb(void) { return (uint8_t const *)&desc_device; }

#define CONFIG_LEN (TUD_CONFIG_DESC_LEN + 2 * TUD_CDC_DESC_LEN + TUD_VENDOR_DESC_LEN)
static const uint8_t desc_config[] = {
    TUD_CONFIG_DESCRIPTOR(1, ITF_TOTAL, 0, CONFIG_LEN, 0x00, 500),
    TUD_CDC_DESCRIPTOR(ITF_CDC0, STR_CDC0, 0x81, 8, 0x02, 0x82, 64),
    TUD_CDC_DESCRIPTOR(ITF_CDC1, STR_CDC1, 0x83, 8, 0x04, 0x84, 64),
    TUD_VENDOR_DESCRIPTOR(ITF_VENDOR, STR_VENDOR, 0x05, 0x85, 64),
};
uint8_t const *tud_descriptor_configuration_cb(uint8_t index) { (void)index; return desc_config; }

#define BOS_LEN (TUD_BOS_DESC_LEN + TUD_BOS_MICROSOFT_OS_DESC_LEN)
#define MS_OS_20_LEN 0xB2
static const uint8_t desc_bos[] = {
    TUD_BOS_DESCRIPTOR(BOS_LEN, 1),
    TUD_BOS_MS_OS_20_DESCRIPTOR(MS_OS_20_LEN, VENDOR_REQUEST_MICROSOFT),
};
uint8_t const *tud_descriptor_bos_cb(void) { return desc_bos; }

#define W(c) c, 0x00
static const uint8_t desc_ms_os_20[] = {
    U16_TO_U8S_LE(0x000A), U16_TO_U8S_LE(MS_OS_20_SET_HEADER_DESCRIPTOR), U32_TO_U8S_LE(0x06030000), U16_TO_U8S_LE(MS_OS_20_LEN),
    U16_TO_U8S_LE(0x0008), U16_TO_U8S_LE(MS_OS_20_SUBSET_HEADER_CONFIGURATION), 0, 0, U16_TO_U8S_LE(MS_OS_20_LEN - 0x0A),
    U16_TO_U8S_LE(0x0008), U16_TO_U8S_LE(MS_OS_20_SUBSET_HEADER_FUNCTION), ITF_VENDOR, 0, U16_TO_U8S_LE(MS_OS_20_LEN - 0x0A - 0x08),
    U16_TO_U8S_LE(0x0014), U16_TO_U8S_LE(MS_OS_20_FEATURE_COMPATBLE_ID), 'W', 'I', 'N', 'U', 'S', 'B', 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0,
    U16_TO_U8S_LE(MS_OS_20_LEN - 0x0A - 0x08 - 0x08 - 0x14), U16_TO_U8S_LE(MS_OS_20_FEATURE_REG_PROPERTY),
    U16_TO_U8S_LE(0x0007), U16_TO_U8S_LE(0x002A),
    W('D'), W('e'), W('v'), W('i'), W('c'), W('e'), W('I'), W('n'), W('t'), W('e'), W('r'),
    W('f'), W('a'), W('c'), W('e'), W('G'), W('U'), W('I'), W('D'), W('s'), W(0),
    U16_TO_U8S_LE(0x0050),
    W('{'), W('6'), W('B'), W('4'), W('4'), W('9'), W('9'), W('A'), W('3'), W('-'),
    W('4'), W('3'), W('9'), W('9'), W('-'), W('4'), W('7'), W('4'), W('1'), W('-'),
    W('B'), W('D'), W('8'), W('A'), W('-'), W('3'), W('2'), W('3'), W('6'), W('5'),
    W('4'), W('0'), W('9'), W('8'), W('2'), W('F'), W('5'), W('}'), W(0), W(0),
};
TU_VERIFY_STATIC(sizeof(desc_ms_os_20) == MS_OS_20_LEN, "MS OS 2.0 descriptor size");

bool tud_vendor_control_xfer_cb(uint8_t rhport, uint8_t stage, tusb_control_request_t const *req) {
    if (stage != CONTROL_STAGE_SETUP) return true;
    if (req->bmRequestType_bit.type == TUSB_REQ_TYPE_VENDOR &&
        req->bRequest == VENDOR_REQUEST_MICROSOFT && req->wIndex == 7)
        return tud_control_xfer(rhport, req, (void *)(uintptr_t)desc_ms_os_20, sizeof desc_ms_os_20);
    return false;
}

static const char *const strings[] = {
    NULL, "instrumento", "Instrumento USB (analizador, osciloscopio, generador)", NULL,
    "Instrumento control", "Instrumento UART", "Instrumento",
};

uint16_t const *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
    (void)langid;
    static uint16_t d[48];
    char serial[2 * PICO_UNIQUE_BOARD_ID_SIZE_BYTES + 1];
    const char *s;
    if (index == STR_LANG) { d[1] = 0x0409; d[0] = (TUSB_DESC_STRING << 8) | 4; return d; }
    if (index >= sizeof strings / sizeof strings[0]) return NULL;
    if (index == STR_SERIAL) { pico_get_unique_board_id_string(serial, sizeof serial); s = serial; }
    else s = strings[index];
    size_t n = strlen(s);
    if (n > 47) n = 47;
    for (size_t i = 0; i < n; i++) d[1 + i] = (uint8_t)s[i];
    d[0] = (uint16_t)((TUSB_DESC_STRING << 8) | (2 * n + 2));
    return d;
}
