# Instrumento USB: especificaciones

Última actualización: 11/12/2026 · Estado: esquemático en curso (rev A).

Qué puede hacer el equipo, visto desde afuera. El detalle de diseño (piezas, pines, valores) está en `boards/instrumento/DISENO.md`. Los valores marcados "estimado" todavía no se midieron.

## Resumen

| | |
|---|---|
| Microcontrolador | RP2350B |
| Conexión a la PC | USB-C, 12 Mbit/s (captura a memoria y después envía) |
| Alimentación | por USB (5 V) |
| Placa | 4 capas, como máximo 100 × 100 mm |
| Costo por placa armada | ~USD 22, estimado (objetivo: menos de USD 25, sin setup fee ni compras mínimas) |

## Analizador lógico

| | |
|---|---|
| Canales | 16 (dos bancos de 8) |
| Velocidad de muestreo | 100 MS/s (hasta 150 MS/s sin overclock, sin probar) |
| Señales útiles | hasta ~20–25 MHz a 100 MS/s (estimado) |
| Profundidad | ~200.000 muestras con 16 canales; el doble con 8 |
| Niveles lógicos | 1,8 a 5 V, elegidos con un jumper: 3,3 V o la tensión VREF que se conecta en el conector |
| Entrada | 100 kΩ a masa, protección ESD y resistencia en serie |
| Trigger | por flanco o por patrón (firmware) |
| Como salida | cada banco puede ser salida: generador de patrones, puente UART (TX = LA0, RX = LA8), I2C/SPI/SWD parciales |
| Conector | header 2 × 12 de 2,54 mm (16 canales, masas, VREF, V+, +5 V) |

## Osciloscopio

| | |
|---|---|
| Canales | 2 simultáneos, o 1 entrelazado |
| Velocidad de muestreo | 35 MS/s por canal; 70 MS/s con 1 canal entrelazado |
| Resolución | 8 bit |
| Ancho de banda útil | ~7 MHz (estimado) |
| Rangos | ±20, ±10, ±5 y ±2 V |
| Impedancia de entrada | 1 MΩ |
| Acople | AC o DC por jumper |
| Trigger | analógico por hardware (comparador), nivel ajustable |
| Profundidad | captura a la memoria del micro, compartida con el analizador |
| Conectores | BNC |

## Generador de señales

| | |
|---|---|
| Salidas | 1 (W1) |
| Resolución | 8 bit |
| Rango | ±4,5 V, salida de 50 Ω |
| Frecuencia | hasta unos MHz (estimado) |
| Al encender | apagado (0 V) hasta que el firmware lo habilita |
| Autocalibración | un jumper conecta W1 a CH1 o a CH2 |
| Conector | BNC |

## Fuente de tensión

| | |
|---|---|
| Salida V+ | 1,8 / 2,5 / 3,3 / 4,0 V, elegida por software; apagada al encender |
| Corriente | limitada por el USB (a definir) |
| También en el conector | +5 V del USB |

## Software

- Programa propio para la PC y biblioteca para MATLAB (en `software/`), por USB con WinUSB, sin drivers.
- Firmware en `firmware/`.

## No incluye (rev A)

- Grabación continua a la PC a alta velocidad.
- Medición de corriente en V+.
- Aislación (la masa es la de la PC).
- 4 canales de osciloscopio (se evaluó y se descartó por costo).
- Acople AC/DC y autocalibración por software (son jumpers).
