"""python -m instrumento [--sim] [--port COMx] [--usb]: identify the device and take one capture."""
import argparse

import numpy as np

from .device import Instrument


def main():
    ap = argparse.ArgumentParser(prog="instrumento")
    ap.add_argument("--sim", action="store_true", help="use the simulated device")
    ap.add_argument("--port")
    ap.add_argument("--usb", action="store_true", help="WinUSB/libusb instead of the serial port")
    a = ap.parse_args()
    with Instrument.open(port=a.port, sim=a.sim, usb=a.usb) as dev:
        i = dev.ident_info
        print(f"firmware {i.fw_version}, protocol {i.proto_version}, {i.sys_hz / 1e6:.0f} MHz, "
              f"serial {i.serial}, capture memory {i.arena_bytes // 1024} KB, hardware {'OK' if i.hw_ok else 'ERROR'}")
        rates = dev.configure(la_rate=10e6, scope_rate=10e6, pretrigger=0.2)
        dev.set_frontend(1, 2.0)
        dev.set_trigger("ch1", edge="rising", level_v=0.0)
        cap = dev.capture(timeout=2, auto_ms=200)
        print(f"rates {rates}; forced={cap.forced}")
        v = cap.ch[1]
        print(f"CH1: {len(v)} samples, {v.min():+.3f} .. {v.max():+.3f} V; "
              f"value at trigger {np.interp(0.0, cap.ch_t[1], v):+.3f} V")
        print(f"LA:  {len(cap.la)} samples, channels toggling: "
              f"{[c for c in range(16) if np.any(np.diff((cap.la >> c) & 1))]}")


if __name__ == "__main__":
    main()
