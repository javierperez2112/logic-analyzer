"""Simulated instrument: speaks the real protocol, so the PC software can be written and
tested without the board. Signals:
  logic: a 16-bit counter at 2 MHz (channel n toggles at 1 MHz / 2**n)
  CH1:   1 V, 100 kHz sine        CH2: 0.5 V, 50 kHz square
"""
import struct

import numpy as np

from . import analog
from . import protocol as P
from .transport import Transport

ARENA_BYTES = 440 * 1024
AWG_BYTES = 16 * 1024
LA_GPIO = list(range(16))


def la_signal(t):
    return (np.floor(t * 2e6).astype(np.int64) & 0xFFFF).astype(np.uint16)


def ch_signal(ch, t, rng):
    if ch == 1:
        v = 1.0 * np.sin(2 * np.pi * 100e3 * t + 0.3)
    else:
        v = 0.5 * np.sign(np.sin(2 * np.pi * 50e3 * t + 0.1))
    return v + rng.normal(0, 0.002, size=np.shape(t))


class SimDevice:
    def __init__(self, seed=1):
        self.rng = np.random.default_rng(seed)
        self.sys_hz = 150_000_000
        self.cfg = None
        self.trig = dict(type=P.TRIG_NONE, edge=0, channel=0, mask=0, value=0, level=128)
        self.gain = [0, 0]
        self.offs = [1000, 1000]
        self.state = P.CAP_IDLE
        self.forced = 0
        self.refined = 0
        self.mask = 0
        self.buf = {}
        self.info = {}
        self.awg_buf = bytearray(b"\x80" * AWG_BYTES)
        self.awg_state = P.AWG_OFF
        self.cal = b""
        self.dip_atten = [analog.DIVIDERS["x20"], analog.DIVIDERS["x20"]]   # physical DIP state

    # -------------------------------------------------------------- commands

    def handle(self, cmd, p):
        h = getattr(self, f"_c{cmd:02x}", None)
        if h is None:
            return P.ST_BAD_CMD, b""
        try:
            r = h(p)
        except struct.error:
            return P.ST_BAD_LEN, b""
        return r if isinstance(r, tuple) else (r, b"")

    def _c01(self, p):  # IDENT
        return P.ST_OK, P.pack("ident_t", P.PROTO_VERSION, 0x0001, self.sys_hz, ARENA_BYTES, AWG_BYTES,
                               b"SIMULADO", bytes(LA_GPIO), 4)[:-3] + b"\x01\x00\x00"

    def _c02(self, p):  # SET_CLOCK
        (khz,) = P.unpack("set_clock_t", p)
        if khz not in (150000, 200000):
            return P.ST_BAD_ARG
        self.sys_hz = khz * 1000
        self.cfg = None
        self.mask = 0
        self.state = P.CAP_IDLE
        return P.ST_OK

    def _c10(self, p):  # CAPTURE_CONFIG
        if len(p) != P.SIZES["capture_config_t"]:
            return P.ST_BAD_LEN
        (la_n, la_div, la_ch, amask, ilv, per, adc_n, adc_div, phase, pre, mode) = P.unpack("capture_config_t", p)
        if mode > P.LA_MODE_RLE or (mode == P.LA_MODE_RLE and (not la_n or la_ch != 16 or amask)):
            return P.ST_BAD_ARG
        if mode == P.LA_MODE_RLE:
            if pre > 100:
                return P.ST_BAD_ARG
            self.cfg = dict(rle=True, la_div=la_div, window=la_n, pre=pre, interleave=False,
                            streams={P.STREAM_LA: dict(n=P.RLE_RING_BYTES // 2, bps=2, period=la_div, t0=-2, pre=0)})
            self.mask, self.state = 0, P.CAP_IDLE
            return P.ST_OK
        la_bps = 2 if la_ch == 16 else 1
        if la_n and (la_n % 4 or la_n < 1024 or la_ch not in (8, 16) or not 1 <= la_div <= 65535):
            return P.ST_BAD_ARG
        if amask > 3 or (amask and (adc_n % 4 or adc_n < 1024 or not 4 <= per <= 16 or not 1 <= adc_div <= 65535
                                    or self.sys_hz / (per * adc_div) > analog.ADC_MAX_HZ)):
            return P.ST_BAD_ARG
        if ilv and (amask != 3 or per % 2) or pre > 100 or (not la_n and not amask):
            return P.ST_BAD_ARG
        if la_n * la_bps + adc_n * bin(amask).count("1") > ARENA_BYTES:
            return P.ST_NO_MEM
        streams = {}
        if la_n:
            streams[P.STREAM_LA] = dict(n=la_n, bps=la_bps, period=la_div, t0=-2)
        for c in (0, 1):
            if amask & (1 << c):
                s0 = per // 2 if (c == 1 and ilv) else 0
                streams[1 + c] = dict(n=adc_n, bps=1, period=per * adc_div, t0=((per - s0) % per) * adc_div)
        for s in streams.values():
            s["pre"] = s["n"] * pre // 100
        self.cfg = dict(streams=streams, interleave=bool(ilv), la_ch=la_ch)
        self.mask = 0
        self.state = P.CAP_IDLE
        return P.ST_OK

    def _c11(self, p):  # TRIGGER
        if len(p) != P.SIZES["trigger_t"]:
            return P.ST_BAD_LEN
        t, e, ch, m, v, lvl = P.unpack("trigger_t", p)
        if t > P.TRIG_CH2 or e > 1 or ch > 15 or lvl > 255:
            return P.ST_BAD_ARG
        self.trig = dict(type=t, edge=e, channel=ch, mask=m, value=v, level=lvl)
        return P.ST_OK

    def _c12(self, p):  # FRONTEND
        g1, g2, o1, o2 = P.unpack("frontend_t", p)
        if g1 > 3 or g2 > 3 or o1 > 4095 or o2 > 4095:
            return P.ST_BAD_ARG
        self.gain, self.offs = [g1, g2], [o1, o2]
        return P.ST_OK

    def _codes(self, ch, t):
        src = 1 if (self.cfg["interleave"] and ch == 2) else ch
        v = ch_signal(src, t, self.rng)
        g, o = self.gain[src - 1], self.offs[src - 1]
        v_adc = 2 * o * analog.DAC_LSB_V - v * analog.PGA_GAIN[g] / self.dip_atten[src - 1]
        return np.clip(np.floor(v_adc / analog.ADC_FULL_SCALE_V * 256), 0, 255).astype(np.uint8)

    def _sample(self, sid, abs_idx):
        s = self.cfg["streams"][sid]
        t = (s["t0"] + abs_idx * s["period"]) / self.sys_hz
        if sid == P.STREAM_LA:
            x = la_signal(t)
            return x if s["bps"] == 2 else (x & 0xFF).astype(np.uint8)
        return self._codes(sid, t)

    def _find_trigger(self, ref, start, limit=1 << 21):
        """First trigger event at abs index >= start of stream `ref`, or None."""
        tr = self.trig
        idx = np.arange(start - 1, start + limit, dtype=np.int64)
        x = self._sample(ref, idx).astype(np.int64)
        x0, x1 = x[:-1], x[1:]
        if tr["type"] == P.TRIG_LA_EDGE:
            b = 1 << LA_GPIO[tr["channel"]]
            hit = ((x0 ^ x1) & b) != 0
            hit &= ((x1 & b) != 0) == (tr["edge"] == P.EDGE_RISING)
        elif tr["type"] == P.TRIG_LA_PATTERN:
            m, v = tr["mask"], tr["value"] & tr["mask"]
            hit = ((x1 & m) == v) & ((x0 & m) != v)
        else:
            lvl = tr["level"]
            hit = (x0 >= lvl) & (x1 < lvl) if tr["edge"] == P.EDGE_RISING else (x0 < lvl) & (x1 >= lvl)
        w = np.flatnonzero(hit)
        return None if len(w) == 0 else int(idx[1 + w[0]])

    def _c20(self, p):  # ARM
        if self.cfg is None:
            return P.ST_NOT_READY
        (auto_ms,) = P.unpack("arm_t", p)
        if self.cfg.get("rle"):
            return self._arm_rle()
        st = self.cfg["streams"]
        tr = self.trig["type"]
        ref = None
        if tr in (P.TRIG_LA_EDGE, P.TRIG_LA_PATTERN) and P.STREAM_LA in st:
            ref = P.STREAM_LA
        elif tr == P.TRIG_CH1 and 1 in st:
            ref = 1
        elif tr == P.TRIG_CH2 and 2 in st and not self.cfg["interleave"]:
            ref = 2
        first = min(st)
        pre_cycles = max((s["pre"] + 8) * s["period"] for s in st.values())
        r = st[ref or first]
        start = -(-(pre_cycles - r["t0"]) // r["period"])
        idx = self._find_trigger(ref, start) if ref is not None else None
        self.forced = int(idx is None)
        if idx is None:
            if tr != P.TRIG_NONE and not auto_ms:
                self.state = P.CAP_WAIT_TRIG       # waits until STOP
                return P.ST_OK
            idx = start
        self.refined = int(not self.forced)
        t_trig = r["t0"] + idx * r["period"]
        self.buf, self.info = {}, {}
        for sid, s in st.items():
            q = (t_trig - s["t0"]) * 65536 // s["period"]
            whole, frac = q // 65536, q % 65536
            a0 = whole - s["pre"]
            self.buf[sid] = self._sample(sid, np.arange(a0, a0 + s["n"], dtype=np.int64))
            self.info[sid] = (s["n"], int(whole - a0), int(frac), s["period"])
        self.mask = sum(1 << sid for sid in st)
        self.state = P.CAP_DONE
        return P.ST_OK

    def _arm_rle(self):
        """Changes-only capture of the counter model: records of (value, run-1)."""
        c = self.cfg
        cap = (ARENA_BYTES - P.RLE_RING_BYTES) // 4
        pre_s = c["window"] * c["pre"] // 100
        pre_rec = cap * c["pre"] // 100
        # the counter changes every sys_hz / 2 MHz cycles: run length in samples
        per_change = max(1, round(self.sys_hz / 2e6 / c["la_div"]))
        arm_at = min(pre_s, pre_rec * per_change)
        idx = None
        if self.trig["type"] in (P.TRIG_LA_EDGE, P.TRIG_LA_PATTERN):
            idx = self._find_trigger(P.STREAM_LA, arm_at + 1, limit=1 << 22)
        self.forced = int(idx is None)
        if idx is None:
            idx = arm_at
        post = min((cap - pre_rec) * per_change, c["window"] - pre_s)
        a0 = max(0, idx - min(pre_s, pre_rec * per_change))
        x = self._sample(P.STREAM_LA, np.arange(a0, idx + post, dtype=np.int64)).astype(np.uint32)
        edges = np.flatnonzero(np.diff(x)) + 1
        starts = np.concatenate([[0], edges])
        runs = np.diff(np.concatenate([starts, [len(x)]]))
        rec = (x[starts] | ((runs - 1) << 16)).astype(np.uint32)
        ti = int(np.searchsorted(starts, idx - a0))
        if ti >= len(starts) or starts[ti] != idx - a0:          # forced: split the run
            j = ti - 1
            first = idx - a0 - starts[j]
            r1 = x[starts[j]] | ((first - 1) << 16)
            r2 = x[starts[j]] | ((runs[j] - first - 1) << 16)
            rec = np.concatenate([rec[:j], [r1, r2], rec[j + 1:]]).astype(np.uint32)
            ti = j + 1
        self.buf = {P.STREAM_LA: rec}
        self.info = {P.STREAM_LA: (len(rec), ti, 0, c["la_div"])}
        self.refined = int(not self.forced)
        self.mask, self.state = 1, P.CAP_DONE
        return P.ST_OK

    def _c21(self, p):  # STOP
        if self.state in (P.CAP_PRETRIG, P.CAP_WAIT_TRIG, P.CAP_POST):
            self.state, self.mask = P.CAP_IDLE, 0
        return P.ST_OK

    def _c22(self, p):  # STATUS
        out = P.pack("status_t", self.state, self.forced, self.awg_state, self.mask, 0, self.refined, self.sys_hz)
        for sid in range(P.NUM_STREAMS):
            n, ti, tf, per = self.info.get(sid, (0, 0, 0, 0)) if self.mask & (1 << sid) else (0, 0, 0, 0)
            out += P.pack("stream_info_t", n, ti, tf, per)
        return P.ST_OK, out

    def _c23(self, p):  # READ
        sid, mode, off, count, step = P.unpack("read_t", p)
        if self.state != P.CAP_DONE:
            return P.ST_NOT_READY
        if sid >= P.NUM_STREAMS or not self.mask & (1 << sid) or mode > 1 or (mode and not step):
            return P.ST_BAD_ARG
        b = self.buf[sid]
        span = count if mode == P.READ_RAW else count * step
        if off + span > len(b):
            return P.ST_BAD_ARG
        if mode == P.READ_RAW:
            return P.ST_OK, b[off:off + count].tobytes()
        x = b[off:off + span].reshape(count, step)
        if sid == P.STREAM_LA:
            lo = np.bitwise_and.reduce(x, axis=1)
            hi = np.bitwise_or.reduce(x, axis=1)
        else:
            lo, hi = x.min(axis=1), x.max(axis=1)
        return P.ST_OK, np.stack([lo, hi], axis=1).astype(b.dtype).tobytes()

    def _c30(self, p):  # AWG_LOAD
        (off,) = P.unpack("awg_load_t", p)
        data = p[P.SIZES["awg_load_t"]:]
        if off > AWG_BYTES or len(data) > AWG_BYTES - off:
            return P.ST_BAD_ARG
        self.awg_buf[off:off + len(data)] = data
        return P.ST_OK

    def _c31(self, p):  # AWG_RUN
        n, div, en = P.unpack("awg_run_t", p)
        if not en:
            self.awg_state = P.AWG_OFF
            return P.ST_OK
        if not n or n % 4 or n > AWG_BYTES or not 1 <= div <= 65535:
            return P.ST_BAD_ARG
        self.awg_state = P.AWG_RUNNING
        self.awg = (n, div)
        return P.ST_OK

    SIM_LOAD_OHMS = 100.0

    def _c40(self, p):  # SUPPLY
        lvl, en = P.unpack("supply_t", p)
        if lvl > 3:
            return P.ST_BAD_ARG
        v = (1.8, 2.5, 3.3, 4.0)[lvl]
        i_ua = v / self.SIM_LOAD_OHMS * 1e6
        lim = getattr(self, "limit_ua", 220000) or 409000
        self.supply_state = dict(v=v if en else 0.0, i=i_ua if en else 0.0, en=bool(en), tripped=False)
        if en and i_ua > lim:
            self.supply_state = dict(v=0.0, i=0.0, en=False, tripped=True)
        return P.ST_OK

    def _c44(self, p):  # SUPPLY_READ
        s = getattr(self, "supply_state", dict(v=0.0, i=0.0, en=False, tripped=False))
        return P.ST_OK, P.pack("supply_meas_t", int(s["v"] * 1000), int(s["i"]), s["en"], s["tripped"], 1)

    def _c45(self, p):  # SUPPLY_LIMIT
        (self.limit_ua,) = P.unpack("supply_limit_t", p)
        return P.ST_OK

    def _c41(self, p):  # IO
        a, b, v = P.unpack("io_t", p)
        return P.ST_BAD_ARG if a > 2 or b > 2 else P.ST_OK

    def _c42(self, p):  # VREF
        return P.ST_OK, (3300).to_bytes(2, "little")

    def _c43(self, p):  # UART
        baud, en = P.unpack("uart_t", p)
        return P.ST_OK if 300 <= baud <= 3_000_000 else P.ST_BAD_ARG

    def _c50(self, p):
        return P.ST_OK, self.cal

    def _c51(self, p):
        if len(p) > P.CAL_BLOB_MAX:
            return P.ST_BAD_LEN
        self.cal = bytes(p)
        return P.ST_OK

    def _c7f(self, p):
        return P.ST_OK


class SimTransport(Transport):
    def __init__(self, device=None):
        self.dev = device or SimDevice()
        self.inbuf = bytearray()
        self.outbuf = bytearray()

    def write(self, data):
        self.inbuf += data
        hs = P.SIZES["proto_hdr_t"]
        while len(self.inbuf) >= hs:
            sync, cmd, seq, ln = P.unpack("proto_hdr_t", self.inbuf)
            if sync != P.PROTO_SYNC_CMD:
                del self.inbuf[0]
                continue
            if ln > P.PROTO_MAX_PAYLOAD:
                self.outbuf += P.frame(cmd, seq, bytes([P.ST_BAD_LEN]), P.PROTO_SYNC_RSP)
                self.inbuf.clear()
                return
            if len(self.inbuf) < hs + ln:
                return
            payload = bytes(self.inbuf[hs:hs + ln])
            del self.inbuf[:hs + ln]
            st, data = self.dev.handle(cmd, payload)
            self.outbuf += P.frame(cmd, seq, bytes([st]) + data, P.PROTO_SYNC_RSP)

    def read(self, n, timeout=2.0):
        if len(self.outbuf) < n:
            raise TimeoutError(f"got {len(self.outbuf)} of {n} bytes")
        out = bytes(self.outbuf[:n])
        del self.outbuf[:n]
        return out
