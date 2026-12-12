# Firmware del instrumento (RP2350B)

C con pico-sdk 2.3.0 y TinyUSB. Arquitectura y cifras: `extra/arquitectura_firmware.md`.

## Compilar

```sh
./build.sh          # usa el SDK de ~/.pico-sdk (extensión de VS Code); genera build/instrumento.uf2
```

Para grabarlo: mantener BOOTSEL al conectar (o mandar el comando `CMD_BOOTSEL`) y copiar `build/instrumento.uf2` a la unidad que aparece.

## Archivos

| Archivo | Qué hace |
|---|---|
| `boards/instrumento.h` | definición de placa (RP2350B, flash de 2 MB) |
| `src/board.h` | mapa de GPIO (ADC: GPIO16 = D9 = MSB; el firmware ordena los bits), direcciones I2C, bits del expansor y **tabla conector → GPIO** del analizador (`LA_GPIO`, completar con el ruteo final) |
| `src/proto.h` | protocolo con la PC (fuente única; `software/` lo verifica en sus pruebas) |
| `src/capture.c` | captura lógica y de los ADC con PIO + DMA, trigger en el núcleo 1 |
| `src/awg.c` | generador (DAC MS9708) |
| `src/ctrl.c` | expansor XL9535, DAC MCP4728, fuente V+, dirección de los bancos, monitor de VREF |
| `src/uart_bridge.c` | puente UART en el conector (TX = LA0, RX = LA8) por el segundo puerto serie |
| `src/calib.c` | calibración en el último sector de la flash |
| `src/usb_desc.c` | USB compuesto: 2 puertos serie + interfaz WinUSB |
| `src/pio/instr.pio` | programas PIO (el del ADC se genera en tiempo de ejecución) |

## Estado

Compila sin advertencias; **no se probó en hardware**. USB 1209:0001 es el VID/PID de prueba de pid.codes: pedir uno propio antes de distribuirlo.

Hecho: modo "solo cambios" del analizador (RLE).

Pendiente: generador de patrones, maestro SPI, frecuencímetro, modo continuo (roll), compresión del osciloscopio.
