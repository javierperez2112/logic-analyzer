"""High-level control of the instrument."""
import json
import math
import time
import warnings
from dataclasses import dataclass, field

import numpy as np

from . import analog
from . import protocol as P

ADC_PERIOD_MIN = 4
ADC_PERIOD_MAX = 16


@dataclass
class Ident:
    proto_version: int
    fw_version: str
    sys_hz: int
    arena_bytes: int
    awg_bytes: int
    serial: str
    la_gpio: list
    chip_rev: int
    hw_ok: bool


@dataclass
class StreamInfo:
    length: int
    trig_index: int
    trig_frac: float
    period_cycles: int


@dataclass
class Status:
    state: int
    forced: bool
    awg_state: int
    stream_mask: int
    overrun: int
    trig_refined: bool
    sys_hz: int
    streams: list


@dataclass
class Capture:
    """A finished capture. Times are seconds relative to the trigger."""
    sys_hz: int
    forced: bool
    la: np.ndarray = None           # uint16, bit n = connector channel n
    la_t: np.ndarray = None
    ch: dict = field(default_factory=dict)      # 1/2 -> volts
    ch_t: dict = field(default_factory=dict)
    interleaved: np.ndarray = None  # CH1 at twice the rate, when interleaved
    interleaved_t: np.ndarray = None
    la_change_t: np.ndarray = None  # changes-only mode: time of each change (s) ...
    la_change_v: np.ndarray = None  # ... and the 16-channel value from then on
    overrun: bool = False

    def la_at(self, t):
        """Logic value at times `t` (changes-only mode)."""
        i = np.searchsorted(self.la_change_t, np.asarray(t), side="right") - 1
        return self.la_change_v[np.clip(i, 0, len(self.la_change_v) - 1)]


class Instrument:
    def __init__(self, transport):
        self.t = transport
        self.seq = 0
        self.ident_info = self.ident()
        if self.ident_info.proto_version != P.PROTO_VERSION:
            raise P.ProtocolError(f"firmware speaks protocol {self.ident_info.proto_version}, "
                                  f"this library {P.PROTO_VERSION}")
        self.sys_hz = self.ident_info.sys_hz
        self.cfg = None
        self.gain = [0, 0]
        self.offs = [analog.offs_code(0), analog.offs_code(0)]
        self.divider = ["x20", "x20"]                        # DIP position 2 of each channel
        self.div_factor = {m: [f, f] for m, f in analog.DIVIDERS.items()}
        self._load_calibration()

    @classmethod
    def open(cls, port=None, sim=False, usb=False):
        if sim:
            from .sim import SimTransport
            return cls(SimTransport())
        if usb:
            from .transport import UsbTransport
            return cls(UsbTransport())
        from .transport import SerialTransport
        return cls(SerialTransport(port))

    def close(self):
        self.t.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    # ------------------------------------------------------------ transport

    def _cmd(self, cmd, payload=b"", stream_bytes=None, timeout=2.0):
        self.seq = (self.seq + 1) & 0xFFFF
        self.t.write(P.frame(cmd, self.seq, payload))
        hdr = self.t.read(P.SIZES["proto_hdr_t"], timeout)
        sync, rcmd, rseq, length = P.unpack("proto_hdr_t", hdr)
        if sync != P.PROTO_SYNC_RSP or rcmd != cmd or rseq != self.seq:
            raise P.ProtocolError(f"bad response header {hdr.hex()}")
        body = self.t.read(length, timeout + length / 500e3) if length else b""
        if not body:
            raise P.ProtocolError("empty response")
        if body[0] != P.ST_OK:
            raise P.DeviceError(cmd, body[0])
        return body[1:]

    # ------------------------------------------------------------ basics

    def ident(self):
        d = self._cmd(P.CMD_IDENT)
        pv, fw, hz, arena, awg, serial, la, rev = P.unpack("ident_t", d)
        hw_ok = bool(d[P.SIZES["ident_t"] - 3]) if len(d) >= P.SIZES["ident_t"] else True
        return Ident(pv, f"{fw >> 8}.{fw & 0xFF}", hz, arena, awg, serial.hex(), list(la), rev, hw_ok)

    def set_overclock(self, on: bool):
        """200 MHz (100 MS/s logic, 33.3 MS/s ADC) or the nominal 150 MHz."""
        self._cmd(P.CMD_SET_CLOCK, P.pack("set_clock_t", 200000 if on else 150000))
        self.sys_hz = self.ident().sys_hz
        self.cfg = None

    def status(self):
        d = self._cmd(P.CMD_STATUS)
        st, forced, awg, mask, ovr, refined, hz = P.unpack("status_t", d)
        off = P.struct.calcsize(P.FMT["status_t"])
        streams = []
        for i in range(P.NUM_STREAMS):
            ln, ti, tf, per = P.unpack("stream_info_t", d, off + i * P.SIZES["stream_info_t"])
            streams.append(StreamInfo(ln, ti, tf / 65536, per))
        return Status(st, bool(forced), awg, mask, ovr, bool(refined), hz, streams)

    # ------------------------------------------------------------ capture setup

    def _adc_timing(self, rate, interleave):
        """(period, div, actual rate) closest to `rate` per ADC."""
        best = None
        for p in range(ADC_PERIOD_MIN, ADC_PERIOD_MAX + 1):
            if interleave and p % 2:
                continue
            div = max(1, min(65535, round(self.sys_hz / (rate * p))))
            while self.sys_hz / (p * div) > analog.ADC_MAX_HZ:
                div += 1
            actual = self.sys_hz / (p * div)
            err = abs(actual - rate) / rate
            if best is None or err < best[0] - 1e-9:
                best = (err, p, div, actual)
        return best[1:]

    def configure(self, la_rate=None, la_channels=16, la_samples=None,
                  scope_rate=None, scope_channels=(1, 2), interleave=False, scope_samples=None,
                  pretrigger=0.5, adc_phase=None, changes_only=False, window=None):
        """Set up the next capture. Rates in samples/s (None = off). Returns actual rates.
        With interleave=True, CH1 is sampled by both ADCs: scope_rate is the combined rate.
        changes_only=True stores only the changes of the 16 logic channels (no scope at the
        same time): depth is ~100,000 changes instead of samples; `window` (s) caps the time."""
        if changes_only:
            if scope_rate or la_channels != 16 or not la_rate:
                raise ValueError("changes_only needs la_rate, 16 channels and no scope")
            la_div = max(1, min(65535, round(self.sys_hz / la_rate)))
            n = int((window or 10.0) * self.sys_hz / la_div)
            n = max(1024, min(n, 0xFFFFFFFC)) // 4 * 4
            self._cmd(P.CMD_CAPTURE_CONFIG, P.pack("capture_config_t", n, la_div, 16, 0, 0, 6, 0, 1, 0xFF,
                                                    int(round(pretrigger * 100)), P.LA_MODE_RLE))
            self.cfg = dict(la=True, la_channels=16, mask=0, interleave=False, rle=True)
            return {"la_rate": self.sys_hz / la_div, "scope_rate": None,
                    "la_samples": None, "window_s": n * la_div / self.sys_hz}
        arena = self.ident_info.arena_bytes
        mask = 0
        if scope_rate:
            mask = 3 if interleave else sum(1 << (c - 1) for c in scope_channels)
        la_bps = 2 if la_channels == 16 else 1
        n_adc = bin(mask).count("1")
        # default depths: split the memory by time, so every stream covers the same window
        if la_rate and la_samples is None and scope_rate and scope_samples is None:
            per_adc_rate = scope_rate / 2 if interleave else scope_rate
            t = arena / (la_rate * la_bps + n_adc * per_adc_rate)
            la_samples, scope_samples = int(t * la_rate), int(t * per_adc_rate)
        elif la_rate and la_samples is None:
            la_samples = (arena - (scope_samples or 0) * n_adc) // la_bps
        elif scope_rate and scope_samples is None:
            scope_samples = (arena - (la_samples or 0) * la_bps) // max(1, n_adc)
        la_samples = (la_samples or 0) // 4 * 4 if la_rate else 0
        scope_samples = (scope_samples or 0) // 4 * 4 if scope_rate else 0

        la_div = max(1, min(65535, round(self.sys_hz / la_rate))) if la_rate else 1
        if scope_rate:
            per_adc = scope_rate / 2 if interleave else scope_rate
            period, adc_div, actual_adc = self._adc_timing(per_adc, interleave)
        else:
            period, adc_div, actual_adc = 6, 1, 0
        cfg = P.pack("capture_config_t", la_samples, la_div, la_channels, mask, int(interleave),
                     period, scope_samples, adc_div, 0xFF if adc_phase is None else adc_phase,
                     int(round(pretrigger * 100)), P.LA_MODE_RAW)
        self._cmd(P.CMD_CAPTURE_CONFIG, cfg)
        self.cfg = dict(la=bool(la_rate), la_channels=la_channels, mask=mask, interleave=interleave,
                        period=period, adc_div=adc_div, rle=False)
        return {"la_rate": self.sys_hz / la_div if la_rate else None,
                "scope_rate": (actual_adc * (2 if interleave else 1)) if scope_rate else None,
                "la_samples": la_samples, "scope_samples": scope_samples}

    def atten(self, ch):
        return self.div_factor[self.divider[ch - 1]][ch - 1]

    def set_divider(self, ch, mode):
        """Tell the software where DIP position 2 of channel `ch` is: "x20" (ON) or "x2" (OFF).
        The instrument cannot read it; a wrong setting scales the readings by ~10."""
        if mode not in analog.DIVIDERS:
            raise ValueError('mode is "x20" or "x2"')
        self.divider[ch - 1] = mode

    def set_divider_factor(self, ch, mode, factor, save=True):
        """Calibrated divider factor of a channel (nominal 20 and 1.950); saved in the instrument."""
        self.div_factor[mode][ch - 1] = float(factor)
        if save:
            self._save_calibration()

    def _load_calibration(self):
        try:
            cal = json.loads(self.calibration().decode() or "{}")
        except (ValueError, UnicodeDecodeError, P.DeviceError):
            return
        for m, f in cal.get("divider", {}).items():
            if m in self.div_factor and len(f) == 2:
                self.div_factor[m] = [float(x) for x in f]

    def _save_calibration(self):
        try:
            cal = json.loads(self.calibration().decode() or "{}")
        except (ValueError, UnicodeDecodeError):
            cal = {}
        cal["divider"] = self.div_factor
        self.write_calibration(json.dumps(cal, separators=(",", ":")).encode())

    def ranges(self, ch):
        """+- full scale of the four gains with the channel's current divider."""
        return analog.ranges(self.atten(ch))

    def set_frontend(self, ch, range_v=20.0, center_v=0.0, divider=None):
        """Input range (+-volts, probe x1) and the voltage shown at mid-screen.
        divider: "x20" or "x2", the DIP position 2 of the channel (default: last one set)."""
        if divider is not None:
            self.set_divider(ch, divider)
        a = self.atten(ch)
        g = analog.gain_code_for_range(range_v, a)
        self.gain[ch - 1] = g
        self.offs[ch - 1] = analog.offs_code(g, center_v, a)
        self._cmd(P.CMD_FRONTEND, P.pack("frontend_t", self.gain[0], self.gain[1], *self.offs))

    def set_trigger(self, kind="none", channel=0, edge="rising", level_v=0.0, mask=0, value=0):
        """kind: none | la_edge | la_pattern | ch1 | ch2."""
        types = {"none": P.TRIG_NONE, "la_edge": P.TRIG_LA_EDGE, "la_pattern": P.TRIG_LA_PATTERN,
                 "ch1": P.TRIG_CH1, "ch2": P.TRIG_CH2}
        t = types[kind]
        level = 0
        if t in (P.TRIG_CH1, P.TRIG_CH2):
            c = t - P.TRIG_CH1
            level = analog.volts_to_code(level_v, self.gain[c], self.offs[c], self.atten(c + 1))
        e = P.EDGE_RISING if edge == "rising" else P.EDGE_FALLING
        self._cmd(P.CMD_TRIGGER, P.pack("trigger_t", t, e, channel, mask, value, level))

    # ------------------------------------------------------------ capture

    def arm(self, auto_ms=0):
        self._cmd(P.CMD_ARM, P.pack("arm_t", auto_ms))

    def stop(self):
        self._cmd(P.CMD_STOP)

    def wait(self, timeout=None, poll=0.01):
        t_end = None if timeout is None else time.monotonic() + timeout
        while True:
            st = self.status()
            if st.state == P.CAP_DONE:
                return st
            if st.state == P.CAP_IDLE:
                raise P.ProtocolError("capture was stopped")
            if t_end and time.monotonic() > t_end:
                self.stop()
                raise TimeoutError("no trigger")
            time.sleep(poll)

    def read(self, stream, offset, count, bps):
        q = P.pack("read_t", stream, P.READ_RAW, offset, count, 0)
        return self._cmd(P.CMD_READ, q, timeout=5.0)

    def read_minmax(self, stream, bins, offset=0, length=None):
        """Overview of a stream: (lo, hi) per bin. ADC: min/max codes. Logic: AND/OR words."""
        st = self.status()
        n = st.streams[stream].length if length is None else length
        step = max(1, (n - offset) // bins)
        bins = min(bins, (n - offset) // step)
        d = self._cmd(P.CMD_READ, P.pack("read_t", stream, P.READ_MINMAX, offset, bins, step))
        dt = np.uint16 if (stream == P.STREAM_LA and self.cfg["la_channels"] == 16) else np.uint8
        a = np.frombuffer(d, dtype=dt).reshape(-1, 2)
        return a[:, 0], a[:, 1], step

    def _la_to_connector(self, raw):
        out = np.zeros(raw.shape, dtype=np.uint16)
        for ch, g in enumerate(self.ident_info.la_gpio):
            out |= ((raw >> np.uint16(g)) & np.uint16(1)) << np.uint16(ch)
        return out

    def fetch(self, st=None):
        """Read a finished capture completely."""
        st = st or self.status()
        cap = Capture(sys_hz=st.sys_hz, forced=st.forced, overrun=bool(st.overrun))
        if self.cfg.get("rle"):
            info = st.streams[P.STREAM_LA]
            rec = np.frombuffer(self.read(P.STREAM_LA, 0, info.length, 4), dtype=np.uint32)
            vals = self._la_to_connector((rec & 0xFFFF).astype(np.uint16))
            runs = (rec >> 16).astype(np.int64) + 1
            start = np.concatenate([[0], np.cumsum(runs)[:-1]])
            ti = info.trig_index if info.trig_index >= 0 else 0
            start -= start[ti] if len(start) else 0
            keep = np.concatenate([[True], vals[1:] != vals[:-1]])   # merge split long runs
            cap.la_change_t = start[keep] * info.period_cycles / st.sys_hz
            cap.la_change_v = vals[keep]
            return cap
        for s in range(P.NUM_STREAMS):
            if not st.stream_mask & (1 << s):
                continue
            info = st.streams[s]
            bps = 2 if (s == P.STREAM_LA and self.cfg["la_channels"] == 16) else 1
            raw = self.read(s, 0, info.length, bps)
            t = (np.arange(info.length) - info.trig_index - info.trig_frac) * info.period_cycles / st.sys_hz
            if s == P.STREAM_LA:
                a = np.frombuffer(raw, dtype=np.uint16 if bps == 2 else np.uint8).astype(np.uint16)
                cap.la, cap.la_t = self._la_to_connector(a), t
            else:
                c = s
                src = 0 if self.cfg["interleave"] else c - 1       # ADC2 sees CH1 when interleaved
                v = analog.code_to_volts(np.frombuffer(raw, dtype=np.uint8), self.gain[src], self.offs[src],
                                         self.atten(src + 1))
                cap.ch[c], cap.ch_t[c] = v, t
        if self.cfg["interleave"] and 1 in cap.ch and 2 in cap.ch:
            t = np.concatenate([cap.ch_t[1], cap.ch_t[2]])
            v = np.concatenate([cap.ch[1], cap.ch[2]])
            order = np.argsort(t, kind="stable")
            cap.interleaved, cap.interleaved_t = v[order], t[order]
        return cap

    def capture(self, timeout=None, auto_ms=0):
        self.arm(auto_ms)
        return self.fetch(self.wait(timeout))

    # ------------------------------------------------------------ generator

    def awg_load(self, codes: bytes):
        for off in range(0, len(codes), 4096):
            self._cmd(P.CMD_AWG_LOAD, P.pack("awg_load_t", off) + bytes(codes[off:off + 4096]))

    def awg_run(self, length, div, enable=True):
        self._cmd(P.CMD_AWG_RUN, P.pack("awg_run_t", length, div, int(enable)))

    def awg_off(self):
        self._cmd(P.CMD_AWG_RUN, P.pack("awg_run_t", 0, 1, 0))

    def _awg_plan(self, freq, min_ppp=8):
        """Buffer length N (multiple of 4), cycles k and divider for `freq`."""
        n_max = self.ident_info.awg_bytes
        best = None
        N = np.arange(4, n_max + 1, 4, dtype=np.float64)
        for k in range(1, 257):
            ok = N / k >= min_ppp
            if not ok.any():
                continue
            div = np.clip(np.rint(self.sys_hz * k / (2 * freq * N)), 1, 65535)
            f = self.sys_hz * k / (2 * div * N)
            err = np.where(ok, np.abs(f - freq) / freq, np.inf)
            i = int(np.argmin(err))
            cand = (err[i], -N[i] / k, int(N[i]), k, int(div[i]), f[i])
            if best is None or cand[:2] < best[:2]:
                best = cand
            if best[0] < 1e-6:
                break
        return best[2], best[3], best[4], best[5]

    def awg_sine(self, freq, amplitude, offset=0.0):
        """Sine output. Amplitude is limited by the output stage's slew rate (~4 MHz at full scale)."""
        amax = analog.awg_max_amplitude(freq)
        if amplitude > amax:
            warnings.warn(f"{amplitude} V at {freq:g} Hz exceeds the slew rate; using {amax:.2f} V")
            amplitude = amax
        if amplitude + abs(offset) > analog.AWG_FULL_V:
            raise ValueError("amplitude + |offset| exceeds +-4.5 V")
        N, k, div, f = self._awg_plan(freq)
        x = np.arange(N) * 2 * math.pi * k / N
        codes = analog.awg_volts_to_code(offset + amplitude * np.sin(x))
        self.awg_load(codes.tobytes())
        self.awg_run(N, div)
        return f

    def awg_arbitrary(self, volts, rate):
        """Play `volts` (length multiple of 4, <= 16384) in a loop at `rate` samples/s."""
        v = np.asarray(volts, dtype=float)
        if len(v) % 4 or len(v) > self.ident_info.awg_bytes:
            raise ValueError("length must be a multiple of 4 and fit the buffer")
        div = max(1, min(65535, round(self.sys_hz / (2 * rate))))
        self.awg_load(analog.awg_volts_to_code(v).tobytes())
        self.awg_run(len(v), div)
        return self.sys_hz / (2 * div)

    # ------------------------------------------------------------ misc

    SUPPLY_LEVELS = (1.8, 2.5, 3.3, 4.0)

    def supply(self, volts=None, limit_ma=200):
        """V+ on the logic connector: 1.8, 2.5, 3.3, 4.0 or None (off).
        limit_ma: over-current trip (cut by hardware in ~0.3 ms); None = maximum (~410 mA)."""
        if volts is None:
            self._cmd(P.CMD_SUPPLY, P.pack("supply_t", 0, 0))
            return
        if volts not in self.SUPPLY_LEVELS:
            raise ValueError(f"supported levels: {self.SUPPLY_LEVELS}")
        self._cmd(P.CMD_SUPPLY_LIMIT, P.pack("supply_limit_t", 0 if limit_ma is None else int(limit_ma * 1000)))
        self._cmd(P.CMD_SUPPLY, P.pack("supply_t", self.SUPPLY_LEVELS.index(volts), 1))

    def supply_read(self):
        """{'volts', 'amps', 'enabled', 'tripped'}: one reading (~140 us); average several for precision."""
        mv, ua, en, tripped, ok = P.unpack("supply_meas_t", self._cmd(P.CMD_SUPPLY_READ))
        if not ok:
            raise P.DeviceError(P.CMD_SUPPLY_READ, P.ST_HW_ERROR)
        return {"volts": mv / 1000, "amps": ua / 1e6, "enabled": bool(en), "tripped": bool(tripped)}

    def io(self, bank_low="input", bank_high="input", value=0):
        m = {"input": P.IO_INPUT, "output": P.IO_OUTPUT, "off": P.IO_OFF}
        self._cmd(P.CMD_IO, P.pack("io_t", m[bank_low], m[bank_high], value))

    def uart(self, baud=115200, enable=True):
        """UART bridge on the second serial port: TX = LA0, RX = LA8."""
        self._cmd(P.CMD_UART, P.pack("uart_t", baud, int(enable)))

    def vref(self):
        return int.from_bytes(self._cmd(P.CMD_VREF), "little") / 1000

    def calibration(self):
        return self._cmd(P.CMD_CAL_READ)

    def write_calibration(self, blob: bytes):
        self._cmd(P.CMD_CAL_WRITE, blob)

    def bootsel(self):
        """Reboot into the UF2 bootloader (drag a new firmware onto the drive)."""
        self._cmd(P.CMD_BOOTSEL)
