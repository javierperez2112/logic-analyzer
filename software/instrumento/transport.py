"""Byte transports: USB serial (CDC 0), WinUSB/libusb (vendor interface) and the simulator."""
import time

USB_VID = 0x1209
USB_PID = 0x0001
VENDOR_ITF = 4
EP_OUT, EP_IN = 0x05, 0x85


class Transport:
    def write(self, data: bytes) -> None:
        raise NotImplementedError

    def read(self, n: int, timeout: float = 2.0) -> bytes:
        """Exactly n bytes or raise TimeoutError."""
        raise NotImplementedError

    def close(self) -> None:
        pass


class SerialTransport(Transport):
    """Protocol over the first CDC port. DTR must be asserted (pyserial does it on open)."""

    def __init__(self, port=None):
        import serial
        import serial.tools.list_ports
        if port is None:
            port = find_serial_port()
        self.s = serial.Serial(port, timeout=0.2)
        self.s.dtr = True
        self.s.reset_input_buffer()

    def write(self, data):
        self.s.write(data)

    def read(self, n, timeout=2.0):
        buf = bytearray()
        t_end = time.monotonic() + timeout
        while len(buf) < n:
            chunk = self.s.read(n - len(buf))
            if chunk:
                buf += chunk
                t_end = time.monotonic() + timeout
            elif time.monotonic() > t_end:
                raise TimeoutError(f"got {len(buf)} of {n} bytes")
        return bytes(buf)

    def close(self):
        self.s.close()


def find_serial_port():
    import serial.tools.list_ports
    for p in serial.tools.list_ports.comports():
        if p.vid == USB_VID and p.pid == USB_PID:
            hwid = (p.hwid or "").upper()
            if "MI_00" in hwid or (p.interface or "").endswith("control") or p.location and p.location.endswith(":1.0"):
                return p.device
    raise IOError("instrument not found (USB 1209:0001)")


class UsbTransport(Transport):
    """Protocol over the vendor interface (WinUSB on Windows). Needs pyusb + libusb."""

    def __init__(self):
        import usb.core
        import usb.util
        self.dev = usb.core.find(idVendor=USB_VID, idProduct=USB_PID)
        if self.dev is None:
            raise IOError("instrument not found (USB 1209:0001)")
        usb.util.claim_interface(self.dev, VENDOR_ITF)
        self.pending = bytearray()

    def write(self, data):
        self.dev.write(EP_OUT, data, timeout=2000)

    def read(self, n, timeout=2.0):
        t_end = time.monotonic() + timeout
        while len(self.pending) < n:
            try:
                self.pending += bytes(self.dev.read(EP_IN, 4096, timeout=200))
                t_end = time.monotonic() + timeout
            except Exception as e:  # usb timeout
                if "timeout" not in str(e).lower() and "timed out" not in str(e).lower():
                    raise
                if time.monotonic() > t_end:
                    raise TimeoutError(f"got {len(self.pending)} of {n} bytes")
        out, self.pending = bytes(self.pending[:n]), self.pending[n:]
        return out

    def close(self):
        import usb.util
        usb.util.release_interface(self.dev, VENDOR_ITF)
