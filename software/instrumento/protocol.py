"""Wire protocol. Mirrors firmware/src/proto.h (tests/test_protocol.py checks it)."""
import struct

PROTO_VERSION = 1
PROTO_SYNC_CMD = 0xA5
PROTO_SYNC_RSP = 0x5A
PROTO_MAX_PAYLOAD = 4104

CMD_IDENT = 0x01
CMD_SET_CLOCK = 0x02
CMD_CAPTURE_CONFIG = 0x10
CMD_TRIGGER = 0x11
CMD_FRONTEND = 0x12
CMD_ARM = 0x20
CMD_STOP = 0x21
CMD_STATUS = 0x22
CMD_READ = 0x23
CMD_AWG_LOAD = 0x30
CMD_AWG_RUN = 0x31
CMD_SUPPLY = 0x40
CMD_IO = 0x41
CMD_VREF = 0x42
CMD_UART = 0x43
CMD_SUPPLY_READ = 0x44
CMD_SUPPLY_LIMIT = 0x45
CMD_CAL_READ = 0x50
CMD_CAL_WRITE = 0x51
CMD_BOOTSEL = 0x7F

ST_OK = 0
ST_BAD_CMD = 1
ST_BAD_LEN = 2
ST_BAD_ARG = 3
ST_BUSY = 4
ST_NO_MEM = 5
ST_NOT_READY = 6
ST_HW_ERROR = 7
STATUS_NAMES = {0: "OK", 1: "BAD_CMD", 2: "BAD_LEN", 3: "BAD_ARG", 4: "BUSY",
                5: "NO_MEM", 6: "NOT_READY", 7: "HW_ERROR"}

STREAM_LA = 0
STREAM_CH1 = 1
STREAM_CH2 = 2
NUM_STREAMS = 3

TRIG_NONE = 0
TRIG_LA_EDGE = 1
TRIG_LA_PATTERN = 2
TRIG_CH1 = 3
TRIG_CH2 = 4

EDGE_RISING = 0
EDGE_FALLING = 1

CAP_IDLE = 0
CAP_PRETRIG = 1
CAP_WAIT_TRIG = 2
CAP_POST = 3
CAP_DONE = 4
CAP_ERROR = 5

AWG_OFF = 0
AWG_WAKING = 1
AWG_RUNNING = 2

READ_RAW = 0
READ_MINMAX = 1

LA_MODE_RAW = 0
LA_MODE_RLE = 1
RLE_RING_BYTES = 32768

IO_INPUT = 0
IO_OUTPUT = 1
IO_OFF = 2

CAL_BLOB_MAX = 2048

# struct formats (little-endian, packed) -- names match the C typedefs
FMT = {
    "proto_hdr_t": "<BBHI",
    "ident_t": "<HHIII8s16sB3x",
    "set_clock_t": "<I",
    "capture_config_t": "<IIBBBBIIBBBx",
    "trigger_t": "<BBBxHHHxx",
    "frontend_t": "<BBHH",
    "arm_t": "<I",
    "stream_info_t": "<IiHxxI",
    "status_t": "<BBBBBBxxI",          # followed by NUM_STREAMS stream_info_t
    "read_t": "<BBxxIII",
    "awg_load_t": "<I4x",
    "awg_run_t": "<IIB3x",
    "supply_t": "<BB",
    "io_t": "<BBH",
    "uart_t": "<IB3x",
    "supply_meas_t": "<HxxiBBBx",
    "supply_limit_t": "<I",
}
SIZES = {k: struct.calcsize(v) for k, v in FMT.items()}
SIZES["status_t"] += NUM_STREAMS * SIZES["stream_info_t"]


class ProtocolError(Exception):
    pass


class DeviceError(Exception):
    def __init__(self, cmd, status):
        super().__init__(f"command 0x{cmd:02X} failed: {STATUS_NAMES.get(status, status)}")
        self.cmd, self.status = cmd, status


def pack(name, *fields):
    return struct.pack(FMT[name], *fields)


def unpack(name, data, offset=0):
    return struct.unpack_from(FMT[name], data, offset)


def frame(cmd, seq, payload=b"", sync=PROTO_SYNC_CMD):
    return struct.pack(FMT["proto_hdr_t"], sync, cmd, seq & 0xFFFF, len(payload)) + payload
