# Instrumento USB: arquitectura de firmware y software

Fecha: 11/12/2026. Hardware de referencia: `boards/instrumento/DISENO.md` (rev A).

## 1. Veredicto

**Es viable y no encontré ningún impedimento.** El RP2350B alcanza para este instrumento si se
acepta el modelo **capturar a memoria y después enviar** (el mismo de un Digilent o un Saleae
chico). No sirve para grabar en continuo a alta velocidad.

| Pregunta | Respuesta |
|---|---|
| ¿Da la memoria? | Sí: 440 KB de captura + 16 KB de generador (medido, ver §3) |
| ¿Da la velocidad de captura? | Sí: el PIO y el DMA mueven los datos sin CPU |
| ¿Da el USB? | Para capturas sí (~0,5 s la memoria llena); para continuo, solo hasta ~400 kS/s |
| ¿Da la CPU? | Sí: no toca las muestras en tiempo real |

## 2. Reparto dentro del RP2350B

```
                 PIO0 (GPIO 0-31)                      DMA          SRAM
 LA0-15  ──────► SM0 captura lógica ────────────────► 2 canales ─► anillo LA
 ADC1    ──────► SM1 captura ADC1  ────────────────► 2 canales ─► anillo CH1
 ADC2    ──────► SM2 captura ADC2  ────────────────► 2 canales ─► anillo CH2
                 SM3 trigger digital ─► IRQ

                 PIO1 (GPIO 16-47)
 DAC     ◄────── SM0 generador       ◄─────────────── 1-2 canales ◄ forma de onda
 CLK ADC ◄────── SM1 dos relojes (en fase o contrafase)
 TRIG1/2 ──────► SM2 trigger analógico ─► IRQ hacia PIO0

 PIO2 (GPIO 0-31): UART, SPI, generador de patrones sobre los bancos en modo salida

 Núcleo 0: USB, comandos, I2C (expansor y DAC de ajuste)
 Núcleo 1: armado y parada de la captura, trigger, reducción min/max
```

- **Un SM por ADC**, para ajustar la fase de muestreo de cada uno por separado (ver §10).
- **Anillos:** el anillo propio del DMA llega solo a 32 KB, así que cada flujo usa dos canales (uno
  copia, el otro recarga la dirección). El FIFO del PIO cubre la recarga.
- **Arranque sincronizado** de los SM de ambos PIO, para que lógica y analógico queden alineados.
  El software descuenta los 3 ciclos de latencia del ADC.
- **Modo mixto:** lógica y analógico pueden ir a frecuencias distintas, en buffers separados.
- C con pico-sdk 2.3.0 y TinyUSB, sin sistema operativo.
- **Arranque del generador:** el DAC arranca dormido (SLEEP = P16 del expansor, activo en alto, 10 k a
  3V3A). El firmware carga media escala en el buffer, arranca el reloj del DAC, baja DAC_SLEEP y espera
  **≥ 3,25 ms** (100 nF en COMP2) antes de dar W1 por válida. Al apagar o entrar en BOOTSEL, el pull-up
  lo vuelve a dormir. P17 del expansor queda libre.
- **Lógico:** solo se permuta dentro de cada banco (0–7 y 8–15); el software lo deshace con una tabla.
- **GPIO47:** el ADC interno mide VREF del lado lógico (divisor 100 k / 120 k con 100 nF).

## 3. Memoria

Compilé un esqueleto (RP2350B, USB con 1 interfaz propia + 2 puertos serie, los programas PIO, los
anillos DMA, el generador y el segundo núcleo). Compila sin advertencias; **no se probó en hardware**.

| | Bytes |
|---|---|
| SRAM principal | 524.288 |
| Buffer de captura | 450.560 (440 KB) |
| Buffer del generador | 16.384 |
| Resto (USB, variables, heap) y huecos de alineación | ~31.000 |
| Libre | ~18.000 |

El código corre desde la flash (24 KB). El firmware completo va a pedir más RAM para las rutinas
críticas: si no entra, la captura baja a 416 KB.

Con 440 KB:

| Modo | Muestras | Duración a velocidad máxima |
|---|---|---|
| Lógico 16 canales | 225.000 | 2,3 ms a 100 MS/s |
| Lógico 8 canales | 450.000 | 4,6 ms a 100 MS/s |
| Osciloscopio 2 canales | 225.000 por canal | 6,9 ms a 33 MS/s |
| 1 canal entrelazado | 450.000 | 6,9 ms a 67 MS/s |
| Mixto (16 lógicos + 2 analógicos) | según reparto | ~1,7 ms |

A menor frecuencia dura más: 16 canales a 1 MS/s son 229 ms; a 100 kS/s, 2,3 s.

La PSRAM (DNP) serviría para capturas largas pero lentas (calculo ≲ 10–20 MS/s, sin verificar), y
leer 8 MB por este USB tarda unos 9 s. No la montaría en la primera placa.

## 4. Frecuencias de muestreo

El chip está especificado a 150 MHz. Propongo **200 MHz** (overclock moderado y muy usado):

- Lógico: 200/N → 100, 50, 25, 20 MS/s… (200 MS/s posible, a medir).
- Osciloscopio: 200/N con N ≥ 6 → **33,3 MS/s**, 25, 20… Entrelazado: **66,7 MS/s**.
- Los 35 y 70 MS/s de la especificación exigirían 210 MHz. No vale la pena.
- Bases de tiempo lentas: el ADC sigue rápido y el firmware descarta o promedia (promediar mejora la
  resolución).

El programa de PC muestra siempre la frecuencia real.

## 5. Trigger

| Tipo | Cómo | Límite |
|---|---|---|
| Flanco o nivel digital | PIO | a velocidad completa |
| Patrón en canales contiguos | PIO | pulsos de menos de ~15 ns pueden escaparse |
| Analógico | comparador TLV3202 → PIO | umbral por el MCP4728 |
| Byte UART, dirección I2C, máscara arbitraria | **no en vivo** a alta velocidad | buscar en la captura |

La captura es circular (hay pre-trigger). El firmware ignora el trigger hasta llenar el pre-trigger,
y después busca la muestra exacta en el buffer, así la posición no depende de la latencia de la
interrupción. Modos automático, normal y único.

## 6. Transferencia por USB

USB de 12 Mbit: espero **0,8–1 MB/s** hacia la PC (hay que medirlo). El driver de TinyUSB del SDK usa
doble buffer en esa dirección.

- **Primero la vista previa, después los datos.** El equipo manda 2.000 pares mín/máx por canal
  (~8 KB, ~10 ms) y la PC pide el detalle del zoom o la captura completa cuando la necesita. Así la
  pantalla no espera los 0,5 s de la memoria llena.
- **Refresco del osciloscopio:** estimo 30–60 cuadros por segundo con trigger repetitivo.
- **Modo continuo (roll):** ~400 kS/s con 16 canales, ~800 kS/s con 8, ~400 kS/s por canal
  analógico. Con compresión por repeticiones (RLE), UART o I2C lentos se pueden grabar mucho rato.

## 7. Interfaz con la PC

Dispositivo USB compuesto:

1. **Interfaz propia (bulk, WinUSB):** la principal. No pide instalar drivers en Windows.
2. **Puerto serie 1:** el mismo protocolo, para MATLAB (`serialport`, sin toolboxes).
3. **Puerto serie 2:** puente UART.

Protocolo binario con tramas (comando, secuencia, largo): identificar, configurar lógica /
osciloscopio / trigger, armar, estado, leer tramo, cargar y arrancar el generador, fuente, E/S,
calibración, reiniciar en modo bootloader.

El equipo manda **datos crudos**; la PC aplica ganancia, offset, inversión de señal y desfasaje.
Los coeficientes de calibración se guardan en la flash del equipo. El firmware se actualiza
arrastrando un archivo UF2.

## 8. Software de PC

- **Biblioteca en Python** (protocolo + calibración), con un **equipo simulado** para programar la
  interfaz sin hardware.
- **Interfaz en PySide6 + pyqtgraph**, con paneles de osciloscopio, lógico y generador.
- **Decodificadores:** exportar a formato sigrok y usar `sigrok-cli`, en vez de reescribirlos.
- **MATLAB:** una clase sobre el puerto serie.
- WaveForms de Digilent **no se puede usar**.

La mayor parte del trabajo del proyecto está acá, no en el firmware.

## 9. Límites que hay que aceptar

- Sin grabación en continuo a MHz.
- Capturas de milisegundos a máxima velocidad, no de segundos.
- Osciloscopio de 8 bit (el MS9280 declara ~7,7 bits efectivos, así que se pierde poco).
- 33 / 67 MS/s en vez de 35 / 70.
- Acople AC/DC por jumper: el programa no lo sabe y hay que indicárselo.
- **Maestro I2C y programador SWD no salen directo:** la dirección de los traductores cambia por
  I2C (decenas de µs). Hacen falta dos canales por línea y una resistencia o un diodo externos.
  UART, SPI y generador de patrones sí funcionan.

## 10. Sin verificar, y cómo probarlo antes de pedir la placa

| Riesgo | Prueba |
|---|---|
| Fase de muestreo del ADC: el MS9280 da 25 ns de retardo **típico**, sin mínimo ni máximo, con un período de 30 ns | Barrer la fase con una señal conocida; el firmware la autocalibra |
| Pérdida de muestras en el anillo DMA con tres flujos y el generador | Generar un contador con un PIO y capturarlo |
| Velocidad real de USB | Medirla con el esqueleto |
| 200 MHz estable | Dejarlo capturando horas |

Se prueba todo con una placa de desarrollo con RP2350B y un módulo con AD9280 (versión de 8 bit
compatible). Lo recomiendo antes de mandar a fabricar.

## 11. Orden de trabajo

0. Prototipo en placa de desarrollo: las pruebas de §10.
1. Protocolo, biblioteca de Python y equipo simulado.
2. Analizador lógico completo con su interfaz (ya es un producto usable).
3. Osciloscopio: calibración, trigger analógico, entrelazado.
4. Generador, Bode, puente UART y extras.

## 12. Especificaciones (estimadas, sin medir)

| | Estándar (150 MHz, dentro de especificación) | Overclock (200 MHz) |
|---|---|---|
| Lógico, 16 canales | 75 MS/s (150 a medir) | 100 MS/s (200 a medir) |
| Lógico, profundidad | 225.000 muestras (16 ch) / 450.000 (8 ch) | igual |
| Lógico, duración a máxima velocidad | 3,1 ms (16 ch) | 2,3 ms (16 ch) |
| Lógico, niveles | 1,65–5 V (VIO por jumper: 3,3 V o VREF externo) | igual |
| Osciloscopio, 2 canales | 30 MS/s c/u | 33,3 MS/s c/u |
| Osciloscopio, 1 canal entrelazado | 50 MS/s (el desfase exacto de medio período exige un período par de 6 ciclos) | 66,7 MS/s |
| Osciloscopio, ancho de banda | ~6 MHz en ±2 V, más en los otros rangos (front-end, a simular) | igual |
| Osciloscopio, resolución | 8 bit (~7,7 efectivos) | igual |
| Osciloscopio, rangos (sonda ×1) | ±20 / ±10 / ±5 / ±2 V; 156 a 16 mV por paso | igual |
| Osciloscopio, profundidad | 225.000 por canal / 450.000 entrelazado | igual |
| Generador, actualización | 75 MS/s | 100 MS/s |
| Generador, salida | ±4,5 V, 50 Ω, 8 bit, 16.384 puntos | igual |
| Generador, seno a plena amplitud | ~4 MHz (LMH6643, 130 V/µs; teórico 4,6 MHz). Más arriba, la biblioteca de PC limita la amplitud a A ≤ SR / (2π·f) | igual |
| Trigger | flanco/nivel/patrón digital; analógico por comparador | igual |
| Fuente V+ | 1,8 / 2,5 / 3,3 / 4,0 V | igual |
| USB | ~0,8–1 MB/s; continuo ~400 kS/s (16 ch) | igual |

## 13. Funcionalidades posibles

Casi todo el cálculo se hace en la PC; el firmware solo captura, genera y mide tiempos.

| Función | Factible | Límite principal |
|---|---|---|
| Bode automático (W1 → circuito → CH1 entrada, CH2 salida) | sí | ~10 Hz–5 MHz; ~70–80 dB de rango promediando (8 bit sin promediar: ~48 dB) |
| Impedancia Z(f) con resistencia shunt | sí | accesorio externo; precisión ~1–5 % |
| Trazador de curvas V-I (diodos, LED, zener ≤ 4,5 V) | sí, modo XY | ±4,5 V y ~90 mA (salida de 50 Ω) |
| FFT, ventanas, promedio | sí | piso ~−48 dBc por 8 bit; mejora promediando |
| THD, SINAD | sí, orientativo | el ADC y el DAC son de 8 bit: no sirve para audio de calidad |
| Mediciones (Vpp, RMS, frecuencia, ciclo, subida) | sí | subida mínima ~50 ns |
| Modo alta resolución (promediando muestras) | sí | ~10–11 bit a baja frecuencia |
| XY, persistencia, canales matemáticos, máscaras, histogramas | sí | solo software |
| Registrador lento (horas) | sí | ~400 kS/s en total |
| Voltímetro DC | sí | ~1 % tras calibrar |
| Decodificadores (UART, I2C, SPI, CAN, 1-Wire, I2S, WS2812…) | sí, con sigrok | se buscan en la captura, sin trigger en vivo |
| Modo estado (reloj externo en un canal) | sí | a medir; estimo ~50 MHz |
| Frecuencímetro y medición de PWM | sí, con PIO | resolución 5–7 ns |
| Generador: estándar, arbitraria, barrido, AM/FM, ráfaga, ruido | sí | el offset consume rango del DAC de 8 bit |
| Generador de patrones (8 o 16 canales) | sí | decenas de MHz |
| Puente UART y maestro SPI | sí | |
| Maestro I2C y programador SWD | parcial | dos canales por línea + componente externo |
| Fuente V+ | sí, 4 niveles | no mide corriente |
| Control desde Python y MATLAB | sí | |

No se puede: más de ~6 MHz analógico (y seno de plena amplitud por encima de ~4 MHz), grabación continua rápida, medir corriente, mediciones aisladas.

## 14. Modo "solo cambios" del analizador (RLE)

Decidido el 11/12/2026: sin PSRAM ni USB rápido; la profundidad y la velocidad percibida se mejoran por firmware.

- El PIO llena un anillo crudo de 32 KB; el núcleo 1 lo recorre y guarda un registro de 4 bytes por cada cambio (valor de los 16 canales + duración). Caben **~104.000 cambios**, sin importar cuánto dure la captura.
- Ventana máxima configurable (por defecto 10 s); pre-trigger por cambios y por tiempo.
- Trigger por flanco o patrón, evaluado en cada muestra: posición exacta.
- Velocidad: **~10–20 MS/s, a medir**. La fija el núcleo 1; si se atrasa, el estado marca "overrun".
- Sin osciloscopio al mismo tiempo (el núcleo 1 está ocupado) ni modo de 8 canales.
- Ejemplos: UART a 115200 muestreado a 10 MS/s ≈ 230.000 cambios/s → ~0,45 s de tráfico continuo, mucho más si hay pausas; contra 22 ms en modo normal.
- Por USB viajan solo los cambios: con buses lentos, la lectura es mucho más rápida.

Pendiente de esta línea: compresión de los datos del osciloscopio (ganancia esperada 1,5–2×) y medir y optimizar el caudal USB real.

## 15. Medición de corriente de V+ (INA226)

Decidido el 11/12/2026. Hardware en `boards/instrumento/DISENO.md`, "Medición de V+".

- INA226 en I2C0 (0x40), shunt de 0,2 Ω: 12,5 µA por cuenta, hasta ±409,6 mA. V+ puede dar unos 200 mA (límite del USB).
- Lectura: tensión real de V+ y corriente, una conversión de 140 µs por lectura; la PC promedia.
- Corte por sobrecorriente **por hardware**: ALERT (SOL, enclavado) baja el EN del LDO sin esperar al firmware (~0,2–0,3 ms, estimado).
- El firmware desactiva la alarma 5 ms al encender V+ (para que la carga inicial de los capacitores no la dispare), lee el nodo EN por P17 (VSUP_EN_RD) cada 20 ms e informa el corte.
- Límite por defecto 220 mA; la biblioteca usa 200 mA si no se indica otro.

## 16. Divisor de entrada ÷20 / ÷2 por canal (DIP SW101/SW201, posición 2)

El micro no lee el DIP: el usuario indica la posición en el software, por canal (`set_divider(ch, "x20" | "x2")` en Python, `setDivider` en MATLAB). Una posición mal indicada escala la lectura por ~10.

| Divisor | DIP pos. 2 | Zin | Rangos (G1G0 = 00/01/10/11) |
|---|---|---|---|
| ÷20 | ON | 1 MΩ | ±20 / ±10 / ±5 / ±2 V |
| ÷1,950 | OFF | ~1,95 MΩ | ±1,95 / ±0,975 / ±0,49 / ±0,195 V (nominal ±2/±1/±0,5/±0,2) |

El factor de cada modo y canal es calibrable y se guarda en la flash del equipo (bloque de calibración, JSON). El firmware no cambia: trabaja en códigos del ADC.

## 17. Orden de bits de los ADC (cambio de hardware)

Los buses de los ADC salen en orden inverso para que queden rectos en la placa: GPIO16 = ADC1 D9 (MSB) … GPIO23 = D2; GPIO24 = ADC2 D9 … GPIO31 = D2. El PIO lee la muestra con GPIO16 como bit 0, así que el byte crudo queda con los bits invertidos.

El firmware lo corrige en un solo lugar (`adc_code()` en `capture.c`, una instrucción `rbit`; se desactiva con `ADC_BITS_REVERSED` en `board.h`), en todo lo que lee datos de los ADC: búsqueda exacta del trigger, mín/máx y lectura. **La PC recibe siempre códigos de 8 bit normales**: Python, el simulador y MATLAB no cambian. La memoria sigue guardando el byte crudo, y el costo es de unos pocos ciclos por muestra al leer.
