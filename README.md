# Instrumento USB: analizador lógico, osciloscopio y generador

Instrumento de medición accesible que se conecta a la PC por USB, en la línea de un Analog Discovery de Digilent. Está basado en un RP2350B y tiene ADC, front-end analógico y DAC externos. Es una sola placa, sin carcasa.

**Estado (rev A):** esquemático terminado; placa de 100 × 90 mm con todas las piezas ubicadas por bloques funcionales (sin pistas todavía); firmware y biblioteca de PC escritos pero **sin probar en hardware**. Nada se fabricó todavía.

## Qué hace

| Función | Resumen |
|---|---|
| Analizador lógico | 16 canales, 75 MS/s (100 con overclock), 1,8–5 V, ~225.000 muestras; modo "solo cambios" para capturas largas |
| Osciloscopio | 2 canales de 8 bit a 30 MS/s (1 canal a 50 MS/s entrelazado), ±2 a ±20 V, 1 MΩ, trigger analógico por hardware |
| Generador | 1 salida de 8 bit, ±4,5 V sin carga, seno a plena amplitud hasta ~4 MHz |
| Fuente | V+ de 1,8 / 2,5 / 3,3 / 4,0 V, hasta ~200 mA, con medición de corriente y corte por sobrecorriente |
| PC | USB-C de 12 Mbit/s; biblioteca en Python y clase de MATLAB |

Las especificaciones completas y actualizadas están en [SPECS.md](SPECS.md). Todos los números salen de hojas de datos y cálculos: todavía no se midió nada.

Costo estimado: ~USD 23 por placa armada (sin setup fee ni compras mínimas). Detalle en [boards/instrumento/PRESUPUESTO.md](boards/instrumento/PRESUPUESTO.md).

## Estructura

| Carpeta | Contenido |
|---|---|
| `boards/instrumento/` | proyecto KiCad (esquemático y placa), [DISENO.md](boards/instrumento/DISENO.md) con la especificación del hardware, presupuesto |
| `firmware/` | firmware del RP2350B (C, pico-sdk) — ver [firmware/README.md](firmware/README.md) |
| `software/` | biblioteca de PC en Python, equipo simulado y clase de MATLAB — ver [software/README.md](software/README.md) |
| `mfg/instrumento/` | archivos de fabricación generados (BOM); no editar a mano |
| `extra/` | investigación previa, arquitectura del firmware, scripts del esquemático y copia del diseño para KiCad 10.0 (`extra/kicad10/`) |

## Abrir el diseño

El proyecto principal está hecho con KiCad 10.99. Para KiCad 10.0 usar la copia de `extra/kicad10/instrumento/`.

## Compilar y probar el software

```sh
cd firmware && ./build.sh                  # genera build/instrumento.uf2
cd software && python -m instrumento --sim # contra el equipo simulado
```

Para grabar el firmware: mantener BOOTSEL al conectar y copiar el `.uf2` a la unidad que aparece.

## Pendiente

- Ruteo de la placa (4 capas, máximo 100 × 100 mm); la ubicación ya está hecha (ver DISENO.md).
- Interfaz gráfica de PC.
- Fabricar, probar y medir.
- VID/PID de USB propio (hoy usa el de prueba de pid.codes).
- Licencia del proyecto.
