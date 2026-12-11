# Instrumento USB: especificaciones

Última actualización: 11/12/2026 · Estado: esquemático terminado (rev A, ERC sin errores); componentes ubicados en la placa (primera pasada), falta rutear.

Qué puede hacer el equipo, visto desde afuera. El detalle de diseño (piezas, pines, valores) está en `boards/instrumento/DISENO.md`, y el del firmware en `extra/arquitectura_firmware.md`. Todo sale de hojas de datos y cálculos: todavía no se simuló ni se midió nada.

"Overclock" significa el micro a 200 MHz en vez de sus 150 MHz nominales.

## Resumen

| | |
|---|---|
| Microcontrolador | RP2350B |
| Conexión a la PC | USB-C, 12 Mbit/s (captura a memoria y después envía) |
| Alimentación | por USB (5 V) |
| Placa | 4 capas, 100 × 90 mm |
| Costo por placa armada | ~USD 24,63, estimado (objetivo: menos de USD 25, sin setup fee ni compras mínimas) |

## Analizador lógico

| | |
|---|---|
| Canales | 16 (dos bancos de 8) |
| Velocidad de muestreo | 75 MS/s; 100 MS/s con overclock. Hay un modo de 150/200 MS/s en el firmware, sin probar |
| Señales útiles | hasta ~15–20 MHz a 75 MS/s |
| Profundidad | ~225.000 muestras con 16 canales; ~450.000 con 8 (banco LA0–7). Memoria compartida con el osciloscopio |
| Modo "solo cambios" | guarda solo las transiciones: ~104.000 cambios por captura, sin importar la duración (ventana configurable, 10 s por defecto); hasta ~10–20 MS/s (estimado); trigger por flanco o patrón; sin osciloscopio simultáneo. Ejemplo: UART a 115200 continuo ≈ 0,45 s de tráfico, mucho más si hay pausas |
| Niveles lógicos | 1,8 a 5 V, elegidos con un jumper: 3,3 V o la tensión VREF que se conecta en el conector |
| Entrada | 100 kΩ a masa, protección ESD y resistencia en serie |
| Trigger | flanco en cualquier canal (por hardware, ve pulsos de ~10 ns); patrón sobre los 16 canales (por software: pulsos de menos de ~20–50 ns pueden escaparse); desde el osciloscopio |
| Modos de trigger | automático, normal y único; pre-trigger de 0 a 100 % |
| Protocolos | decodificación sobre la captura (sin trigger por protocolo en vivo) |
| Como salida | la dirección se elige por banco de 8 (LA0–7 y LA8–15), no por canal. Puente UART (TX = LA0, RX = LA8 del conector) y salidas estáticas; previstos: generador de patrones y maestro SPI. I2C/SWD parciales |
| Conectores | dos tiras 2 × 5 de 2,54 mm, una por banco (J501 = LA0–7, J502 = LA8–15; masas en los pines 5 y 6), y un conector 1 × 4 aparte para VREF, V+, +5 V y GND (J503) |
| Indicadores de dirección | un LED rojo por banco (D501, D502): encendido = el banco es salida. Funcionan aunque VIO sea 1,8 V |

## Osciloscopio

| | |
|---|---|
| Canales | 2 simultáneos, o 1 entrelazado |
| Velocidad de muestreo | 30 MS/s por canal (50 entrelazado); 33,3 MS/s (66,7 entrelazado) con overclock |
| Resolución | 8 bit |
| Ancho de banda útil | ~6 MHz en ±2 V, más en los otros rangos (limitado también por la velocidad de muestreo) |
| Rangos | ±20, ±10, ±5 y ±2 V (atenuador ÷20); ±1,95, ±0,975, ±0,49 y ±0,195 V (atenuador ÷2, que en realidad divide por 1,95; nominal ±2/±1/±0,5/±0,2 V) |
| Impedancia de entrada | 1 MΩ con ÷20 (sirve para puntas ×10); ~2 MΩ con ÷2 (usar punta ×1) |
| Acople y atenuador | un DIP switch de 2 posiciones y 50 V por canal, detrás del BNC (se mueve con una punta): 1 = AC/DC (ON = DC), 2 = ÷20/÷2 (ON = ÷20). El equipo no lee el DIP: el modo de cada canal se elige en el programa, y el factor de cada modo es calibrable y se guarda en el equipo |
| Profundidad | ~225.000 muestras por canal con los dos; ~450.000 con uno o entrelazado |
| Trigger | analógico por hardware (comparador, nivel ajustable) o desde el analizador lógico, con la posición exacta en los datos |
| Conectores | BNC |

## Generador de señales

| | |
|---|---|
| Salidas | 1 (W1) |
| Resolución | 8 bit, 16.384 puntos de forma de onda |
| Actualización | 75 MS/s; 100 MS/s con overclock |
| Rango | ±4,5 V sin carga; ±2,25 V sobre 50 Ω (salida de 50 Ω) |
| Frecuencia | seno a plena amplitud hasta ~4 MHz (límite del operacional de salida); más alto con menos amplitud |
| Al encender | apagado (0 V); tarda ~4 ms en estar listo al habilitarlo |
| Autocalibración | un jumper conecta W1 a CH1 o a CH2 |
| Conector | BNC |

## Fuente de tensión

| | |
|---|---|
| Salida V+ | 1,8 / 2,5 / 3,3 / 4,0 V, elegida por software; apagada al encender |
| Corriente máxima | ~200 mA (lo que deja el USB después del consumo de la placa) |
| Medición | corriente de 0 a ~400 mA con resolución de ~12,5 µA y tensión real de V+; unas miles de lecturas por segundo (consumo y registro, no picos de µs) |
| Protección | corte por sobrecorriente con límite elegible, por hardware en ~0,3 ms (estimado) |
| También en el conector | +5 V del USB |

## Software y conexión

- **USB:** una interfaz WinUSB para el programa de PC y dos puertos serie: uno con el mismo protocolo (para MATLAB con `serialport`, sin toolboxes) y otro para el puente UART. Sin drivers en Windows.
- **Programa de PC:** Python (PySide6 + pyqtgraph), con decodificadores de protocolos a través de sigrok-cli. Biblioteca en Python y clase de MATLAB.
- **Funciones previstas en software:** Bode automático, FFT, mediciones, XY, trazador de curvas V-I, modo de alta resolución, registrador lento (~400 kS/s en total).
- **Firmware:** se actualiza arrastrando un archivo UF2 (modo BOOTSEL o por comando). La calibración se guarda en la flash del equipo.
- **Estado:** biblioteca y equipo simulado en curso; la interfaz gráfica todavía no.
- **Pendiente antes de distribuirlo:** un VID/PID de USB propio (hoy usa el de prueba de pid.codes).

## No incluye (rev A)

- Grabación continua a la PC a alta velocidad.
- RAM externa y USB de alta velocidad (se evaluaron; se descartaron por costo). La PSRAM queda como footprint sin montar.
- Aislación (la masa es la de la PC).
- 4 canales de osciloscopio (se evaluó y se descartó por costo).
- Acople AC/DC, atenuador y autocalibración controlados por software (son DIP switches y un jumper).
