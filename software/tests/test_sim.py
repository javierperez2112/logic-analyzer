"""End-to-end checks of the library against the simulated device."""
import unittest
import warnings

import numpy as np

from instrumento import Instrument, protocol as P
from instrumento import analog


class TestSim(unittest.TestCase):
    def setUp(self):
        self.dev = Instrument.open(sim=True)

    def test_ident(self):
        i = self.dev.ident_info
        self.assertEqual(i.proto_version, P.PROTO_VERSION)
        self.assertEqual(i.arena_bytes, 440 * 1024)
        self.assertTrue(i.hw_ok)

    def test_logic_edge_trigger(self):
        r = self.dev.configure(la_rate=50e6, la_channels=16, pretrigger=0.25)
        self.assertAlmostEqual(r["la_rate"], 50e6)
        self.assertEqual(r["la_samples"], 440 * 1024 // 2 // 4 * 4)
        self.dev.set_trigger("la_edge", channel=3, edge="rising")
        cap = self.dev.capture(timeout=1)
        self.assertFalse(cap.forced)
        i = int(np.argmin(np.abs(cap.la_t)))
        bit = (cap.la >> 3) & 1
        self.assertEqual(bit[i], 1)
        self.assertEqual(bit[i - 1], 0)
        self.assertAlmostEqual(i / len(cap.la), 0.25, places=2)

    def test_scope_level_trigger_and_volts(self):
        self.dev.configure(scope_rate=20e6, scope_channels=(1, 2), pretrigger=0.5)
        self.dev.set_frontend(1, 2.0)        # +-2 V range
        self.dev.set_frontend(2, 1.0)
        self.dev.set_trigger("ch1", edge="rising", level_v=0.5)
        cap = self.dev.capture(timeout=1)
        v, t = cap.ch[1], cap.ch_t[1]
        self.assertAlmostEqual(v.max(), 1.0, delta=0.05)
        self.assertAlmostEqual(v.min(), -1.0, delta=0.05)
        lsb = 4.0 / 256
        self.assertAlmostEqual(np.interp(0.0, t, v), 0.5, delta=3 * lsb)
        self.assertGreater(np.interp(1e-6, t, v), np.interp(-1e-6, t, v))   # rising
        self.assertAlmostEqual(np.max(np.abs(cap.ch[2])), 0.5, delta=0.05)

    def test_interleave_rates(self):
        # 150 MHz: even PIO period needed for an exact half-period offset -> 6 cycles -> 50 MS/s
        r = self.dev.configure(scope_rate=70e6, interleave=True)
        self.assertAlmostEqual(r["scope_rate"], 50e6)
        self.dev.set_overclock(True)
        r = self.dev.configure(scope_rate=70e6, interleave=True)
        self.assertAlmostEqual(r["scope_rate"], 200e6 / 3, delta=1)
        r2 = self.dev.configure(scope_rate=40e6, scope_channels=(1, 2))
        self.assertAlmostEqual(r2["scope_rate"], 200e6 / 6, delta=1)

    def test_interleave_doubles_rate(self):
        r = self.dev.configure(scope_rate=50e6, interleave=True)
        self.dev.set_frontend(1, 2.0)
        self.dev.set_trigger("ch1", level_v=0.0)
        cap = self.dev.capture(timeout=1)
        dt = np.diff(cap.interleaved_t)
        self.assertAlmostEqual(np.median(dt), 1 / r["scope_rate"], delta=1e-10)
        x = cap.interleaved
        self.assertLess(np.max(np.abs(np.diff(x))), 0.1)    # smooth: both ADCs see CH1 in step

    def test_mixed_capture_aligned(self):
        self.dev.configure(la_rate=25e6, scope_rate=25e6, scope_channels=(1,), pretrigger=0.5)
        self.dev.set_frontend(1, 2.0)
        self.dev.set_trigger("la_edge", channel=0)
        cap = self.dev.capture(timeout=1)
        self.assertLess(abs(cap.la_t[0] - cap.ch_t[1][0]), 1e-6)

    def test_changes_only(self):
        r = self.dev.configure(la_rate=10e6, changes_only=True, window=1.0, pretrigger=0.1)
        self.assertAlmostEqual(r["la_rate"], 10e6)
        self.dev.set_trigger("la_edge", channel=5, edge="falling")
        cap = self.dev.capture(timeout=1)
        self.assertFalse(cap.forced)
        t, v = cap.la_change_t, cap.la_change_v
        i = int(np.flatnonzero(t == 0)[0])
        self.assertEqual((v[i] >> 5) & 1, 0)
        self.assertEqual((v[i - 1] >> 5) & 1, 1)
        self.assertTrue(np.all(np.diff(t) > 0))
        # the counter changes every 0.5 us: far longer than 440 KB of raw samples
        span = t[-1] - t[0]
        self.assertGreater(span, 0.04)
        self.assertAlmostEqual(np.median(np.diff(t)), 0.5e-6, delta=1e-9)
        self.assertEqual(int(cap.la_at(t[i] + 1e-9)), int(v[i]))

    def test_minmax_overview(self):
        self.dev.configure(scope_rate=10e6, scope_channels=(1,))
        self.dev.set_frontend(1, 2.0)
        self.dev.capture(timeout=1, auto_ms=10)
        lo, hi, step = self.dev.read_minmax(P.STREAM_CH1, 1000)
        self.assertEqual(len(lo), 1000)
        self.assertTrue(np.all(lo <= hi))

    def test_auto_forces_without_trigger(self):
        self.dev.configure(scope_rate=10e6, scope_channels=(1,))
        self.dev.set_frontend(1, 2.0)
        self.dev.set_trigger("ch1", level_v=1.9)            # never reached
        cap = self.dev.capture(timeout=1, auto_ms=50)
        self.assertTrue(cap.forced)

    def test_awg_slew_limit(self):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            self.dev.awg_sine(4.4e6, 4.5)
            self.assertTrue(any("slew" in str(x.message) for x in w))
        f = self.dev.awg_sine(1234.5, 1.0)
        self.assertAlmostEqual(f, 1234.5, delta=1234.5 * 1e-4)
        self.assertAlmostEqual(analog.awg_max_amplitude(4e6), 4.5, delta=0.01)
        self.assertLess(analog.awg_max_amplitude(8e6), 2.3)

    def test_errors(self):
        with self.assertRaises(P.DeviceError):
            self.dev.configure(la_rate=1e6, la_samples=500)        # < 1024
        with self.assertRaises(ValueError):
            self.dev.supply(5.0)
        self.dev.supply(3.3)
        self.assertAlmostEqual(self.dev.vref(), 3.3)

    def test_supply_current_and_trip(self):
        self.dev.supply(3.3, limit_ma=100)            # simulated load: 100 ohm -> 33 mA
        r = self.dev.supply_read()
        self.assertTrue(r["enabled"])
        self.assertAlmostEqual(r["amps"], 0.033, delta=1e-4)
        self.dev.supply(4.0, limit_ma=20)             # 40 mA > 20 mA: cut
        r = self.dev.supply_read()
        self.assertTrue(r["tripped"])
        self.assertFalse(r["enabled"])

    def test_divider_x2(self):
        sim = self.dev.t.dev
        sim.dip_atten[0] = 1.96                      # the real board's divider, slightly off nominal
        self.dev.configure(scope_rate=10e6, scope_channels=(1,))
        self.dev.set_frontend(1, 2.0, divider="x2")  # +-1.95 V range: the 1 V sine fills half
        self.assertEqual(self.dev.gain[0], 0)
        cap = self.dev.capture(timeout=1, auto_ms=10)
        self.assertAlmostEqual(cap.ch[1].max(), 1.0 * 1.950 / 1.96, delta=0.02)
        self.dev.set_divider_factor(1, "x2", 1.96)   # calibrate -> stored in the instrument
        again = Instrument(self.dev.t)
        self.assertAlmostEqual(again.div_factor["x2"][0], 1.96)
        again.set_frontend(1, 0.2, divider="x2")
        self.assertEqual(again.gain[0], 3)
        self.assertAlmostEqual(again.ranges(1)[3], 0.196, delta=1e-3)

    def test_calibration_roundtrip(self):
        self.dev.write_calibration(b"hola")
        self.assertEqual(self.dev.calibration(), b"hola")


if __name__ == "__main__":
    unittest.main()
