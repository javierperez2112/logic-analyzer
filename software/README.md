# Software de PC

## Python (`instrumento/`)

```sh
pip install numpy pyserial          # pyusb + libusb solo para la interfaz WinUSB (--usb)
python -m instrumento --sim         # contra el equipo simulado
python -m instrumento --port COM5   # contra el equipo real
python -m unittest discover -s tests -t .
```

```python
from instrumento import Instrument
dev = Instrument.open(sim=True)                 # o port="COM5"
dev.configure(scope_rate=30e6, scope_channels=(1, 2), pretrigger=0.5)
dev.set_frontend(1, range_v=2.0)
dev.set_trigger("ch1", edge="rising", level_v=0.5)
cap = dev.capture(timeout=1)                    # cap.ch[1] en volts, cap.ch_t[1] en s (0 = trigger)
dev.awg_sine(10e3, 1.0)
```

`sim.py` habla el mismo protocolo que el firmware: sirve para escribir la interfaz gráfica sin la placa. Las pruebas comparan `protocol.py` con `firmware/src/proto.h` (constantes y tamaños de estructuras, compilando con gcc si está).

## MATLAB (`matlab/Instrumento.m`)

Por el primer puerto serie del equipo; no necesita toolboxes. Ver la ayuda de la clase. Sin probar contra el equipo.

## Pendiente

Interfaz gráfica (PySide6 + pyqtgraph), decodificadores con sigrok-cli, calibración, Bode y FFT.
