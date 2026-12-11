# Instrumento USB (analizador lógico + osciloscopio + generador): investigación

Fecha: 11/12/2026. Los precios son en USD, sin envío ni impuestos, y cambian.
Los precios de chips son del stock del fab ese día (1 unidad).

## 1. Conclusión

- **Si solo querés un analizador lógico, no conviene diseñarlo.** El WeAct Logic Analyzer V2 cuesta unos USD 10 (16 canales, 200 MHz, USB 3.0).
- Lo que falta en el mercado barato es un **instrumento integrado**: analizador bueno + osciloscopio con entrada decente + generador + fuente, con un solo programa. Por debajo de los USD 230 no encontré ninguno que haga bien las cuatro cosas.
- **Recomendación:**
  - Si querés un osciloscopio y un generador de verdad y estás dispuesto a escribir Verilog: **FPGA** con módulo Tang Primer 20K (opción D).
  - Si la prioridad es el analizador, gastar poco y programar en C: **CH32H417** (opción C), validando antes con la placa de USD 10. Plan B: **RP2350B**.

## 2. Qué existe

### Comerciales

| Equipo | Precio aprox. | Lógico | Analógico | Otros |
|---|---|---|---|---|
| Clon FX2 ("Saleae 8") | 5–10 | 8 ch, 24 MHz | – | sigrok |
| Sipeed SLogic Combo 8 | 12–17 | 8 ch, 80 MHz | – | debugger, UART |
| WeAct LA V2 | ~10 | 16 ch, 200 MHz (USB3); 20 MHz (USB2) | – | UART, CMSIS-DAP; firmware cerrado |
| Sipeed SLogic 16U3 | 59–70 | 16 ch, 200 MHz (800 MHz con 4) | – | USB 3.0 |
| DSLogic Plus | 149 | 16 ch, hasta 400 MHz | – | 256 Mbit de memoria |
| Saleae Logic 8 | 499 | 8 ch | 8 ch | software muy pulido |
| EspoTek Labrador | ~29 | 2 ch, 3 MS/s | 2 ch, 750 kS/s | generador 1 MS/s, fuente |
| Flea-Scope | 18–25 | sí | 18 MS/s | corre en el navegador |
| PSLab | 60–90 | 4 ch, 4 MHz | 4 ch, 2 MS/s | educativo |
| Picotronix (crowdfunding) | desde 134 | 8–14 ch | 2 ch | 2× Pico 2, pantalla |
| ADALM2000 | 230–260 | 16 DIO | 2 ch, 100 MS/s, 12 bit | generador, Scopy |
| Analog Discovery 3 | 379 (249 académico) | 16 DIO | 2 ch, 125 MS/s, 14 bit, 30 MHz con BNC | generador 12 MHz, fuentes ±5 V |

Para referencia de costo: el AD2 usa una FPGA Spartan-6, ADC AD9648 y DAC AD9717. Con un microcontrolador no se llega a eso.

### Proyectos abiertos que sirven de base

| Proyecto | Chip | Qué hace | Licencia |
|---|---|---|---|
| [Analizador Q2H2](https://oshwhub.com/q2h2/project_bszkxrnf) | CH32H417 | 16 ch a 200 MHz + 2 entradas analógicas de 20 MS/s (de a una), umbral 0,8–2,3 V, software basado en PulseView | GPL-3.0 |
| [Port WEU6](https://github.com/P1nkDog/U3LogicAnalyzer-WEU6) | CH32H417WEU6 | El anterior en el encapsulado QFN68 | no declarada |
| [U3LogicAnalyzer](https://github.com/vanbwodonk/U3LogicAnalyzer) | PC | PulseView con soporte CH32H417 | GPL-3.0 |
| [PocketDebugKit](https://github.com/Val1ent/PocketDebugKit) | CH32H417 | GUI en PySide6, 19 decodificadores, patrones; muestreo lento (1 MHz), pre-1.0 | GPL-3.0 |
| [gusmanb/logicanalyzer](https://github.com/gusmanb/logicanalyzer) | RP2040/RP2350 | 24 ch, 100 MS/s (400 en ráfaga con overclock), entradas 1,65–5,5 V | GPL-3.0 |
| [sigrok-pico](https://github.com/pico-coder/sigrok-pico) | RP2040/RP2350 | lógico + analógico en PulseView; driver ya integrado a sigrok | – |
| [PicoLab](https://github.com/CoretechR/PicoLab) | RP2350B | scope 4 ch (~400 kHz), lógico 8 ch 100 MS/s, fuente; interfaz web | GPL-3.0 |
| [G474 Swiss Knife](https://github.com/Dark2C/STM-G474-Signal-Swiss-Knife) | STM32G474 | scope, lógico 1 ch, FFT, generador; GUI en Python | MIT |
| [ProbePen](https://github.com/clowrey/probepen-ai) | RP2354B + AD9288 | scope 2 ch de hasta 75–125 MS/s (diseño, **no fabricado ni probado**) | GPL-3.0 |

Si reutilizás código GPL, lo tuyo que lo incluya también tiene que ser GPL.

## 3. Opciones de diseño

El cuello de botella es el **USB**. Full Speed da ~1 MB/s: solo permite capturar a RAM y después enviar. High Speed da ~40 MB/s. USB 3.0 permite enviar en continuo a cientos de MB/s.

### A. RP2350B ("el seguro")

- Chip USD 1,28. QFN80, fácil de soldar con stencil. Documentación y comunidad excelentes. PIO ideal para capturar.
- Lógico: 16 ch, 100 MS/s (más con overclock). Profundidad limitada a la RAM interna (520 KB). La PSRAM externa es demasiado lenta para esas velocidades.
- Scope: el ADC interno (500 kS/s, ~9 bits efectivos) no alcanza. Con 2× MS9280 (10 bit, 35 MS/s, USD 1,54 c/u) mejora mucho, pero los 48 pines quedan muy justos.
- Contra: USB Full Speed.
- Usar revisión A3 o A4 del chip: las anteriores tienen el error E9 de fuga en las entradas.

### B. STM32G474 ("analógico primero")

- Chip USD 4–5. 5 ADC de 12 bit a 4 MS/s, DAC internos, comparadores (trigger analógico real) y operacionales.
- El mejor scope/generador de baja frecuencia (audio, control, potencia) con menos componentes.
- Contra: analizador lógico flojo (del orden de 10–20 MS/s) y USB Full Speed. No encaja con tu prioridad.

### C. CH32H417 ("el que más da por el precio") — recomendado

- Chip USD 3,32 (CH32H417WEU6, QFN68, 196 en stock). RISC-V de doble núcleo a 400 MHz, 896 KB de RAM, USB 3.0 y 2.0 HS.
- Interfaz paralela rápida (UHSIF), HSADC de 10 bit a 20 MS/s, 2 ADC de 12 bit, 2 DAC de 12 bit, 3 operacionales/comparadores.
- Lógico: 16 ch en continuo a la PC. Un port recomienda 162,5 MHz como máximo con 16 ch (200 MHz con 8), porque 16 ch × 200 MHz supera lo que sostiene USB 3.0. Es un límite calculado, no una medición.
- Scope: 20 MS/s, o sea ~5 MHz de ancho de banda útil.
- Ya hay firmware abierto del analizador.
- Contras: chip nuevo, manual técnico solo en chino, comunidad chica, y el USB 3.0 exige 4 capas con impedancia controlada y buen ruteo. En QFN68 el bus paralelo es de 16 bits, así que no entran a la vez 16 canales lógicos y un ADC externo.

### D. FPGA, con un módulo Tang Primer 20K ("el más capaz")

**No conviene soldar la FPGA suelta:** en el fab el GW2AR-18 (QFN88) cuesta USD 43,6 y el GW1NR-9 USD 23,4. El módulo [Tang Primer 20K](https://wiki.sipeed.com/hardware/en/tang/tang-primer-20k/primer-20k.html) cuesta unos USD 21 y ya trae GW2A-18, 128 MB de DDR3, flash y reguladores. Mide 67,6 × 30 mm y entra en un zócalo SODIMM DDR3 de 204 pines (USD 1 en el fab). Tiene 103 E/S.

La placa propia lleva solo lo analógico y el USB, sin BGA ni ruteo de DDR3.

| Función | Con FPGA |
|---|---|
| Analizador lógico | 16 ch (o más), 100–200 MS/s, triggers complejos |
| Osciloscopio | 2 ch simultáneos, 8 bit, 100 MS/s (AD9288), ~20 MHz según el front-end |
| Generador | 2 ch arbitrarios, 8 bit, hasta 125 MS/s (3PD9708E) |
| Memoria | 128 MB: 0,6 s de 16 ch lógicos a 100 MS/s, 0,3 s con los 2 analógicos |
| USB 2.0 HS | ~40 MB/s: continuo hasta ~20 MS/s en 16 ch; más rápido, captura a RAM |

USB, dos caminos:
- **FT232H** (USD 9,36): FIFO paralela, lo más simple. Recomendado para la primera placa.
- **PHY USB3300** (USD 1,41): más barato, pero hay que poner el dispositivo USB dentro de la FPGA.

Costo estimado de componentes por unidad: módulo 21, zócalo 1, USB 9, ADC 13, DACs 6, entradas digitales 2, front-end 9, salidas 4, fuentes 5, varios 6 = **~USD 70–80**. Primera tanda (5 PCB, componentes para 2, envío e impuestos): **~USD 220–300**.

En contra:
- Hay que escribir Verilog: captura, triggers, controlador de DDR3, USB y generador. Es la mayor parte del trabajo.
- Herramientas de Gowin (gratuitas); el flujo abierto es parcial.
- La resolución es de 8 bit, contra 14 del Analog Discovery.
- Dependés de que Sipeed siga fabricando el módulo.

Base reutilizable: [openlogicbit](https://github.com/ultraembedded/openlogicbit) (analizador con FT232H y DDR3), [sump2](https://github.com/blackmesalabs/sump2) (analizador, GPL-3.0), [ScopeFun](https://www.scopefun.com/) (instrumento completo con Artix-7, como referencia).

Prototipo sin diseñar nada: Primer 20K con su placa Dock (~USD 35), que trae un PHY USB HS (USB3317).

Antes de diseñar: contar en el esquemático cuántas E/S del módulo son de 3,3 V (algunos bancos trabajan a 1,5 V; hacen falta unas 75) y elegir el zócalo con la altura y la muesca correctas.

#### Otras FPGA

| | iCE40UP5K | iCE40HX4K | GW2A-18 (Primer 20K) | ECP5-25F (Colorlight i5) |
|---|---|---|---|---|
| LUT | 5,3K | 7,7K (con herramientas abiertas) | 20,7K | 24K |
| RAM interna | 143 KB (SPRAM + EBR) | 16 KB | 103 KB | 126 KB |
| Memoria externa | ninguna en el chip | hay que agregar SDRAM | 128 MB DDR3 en el módulo | 8 MB SDRAM de 32 bit en el módulo |
| E/S | 39 | 107 (TQFP144) | 103 | ~106 |
| Precio | 12,6 (sin stock) | 15,7 (sin stock) | módulo ~21 | módulo ~15–35 |
| Flujo abierto | completo | completo | parcial | completo |

- **iCE40:** bastante peor para este instrumento y no sale más barato. La UP5K es lenta (no llega a 100 MS/s) y tiene pocas patas. La HX4K sirve para una versión reducida (16 ch, ~8.000 muestras). En el fab, HX4K, HX8K y UP5K no tienen stock.
- **ECP5 con módulo [Colorlight i5](https://github.com/wuxx/Colorlight-FPGA-Projects):** la alternativa si se quieren herramientas abiertas (yosys y nextpnr; LiteX para la SDRAM, LUNA para USB). Usa zócalo SODIMM DDR2 de 200 pines (USD 3,4). Es una placa reaprovechada con pinout relevado por la comunidad; verificar la tensión de las E/S.

### Descartadas

| Opción | Por qué no |
|---|---|
| FPGA suelta (BGA o QFN) | Mucho más cara que el módulo; BGA no se suelda a mano |
| Cypress FX2LP | Viejo y caro en el fab (USD 10,7 el chip) |
| ESP32-P4 | Atractivo (32 MB de PSRAM, USB HS), pero QFN104 de paso 0,35 mm, sin stock y solo ensamblado estándar |
| STM32H7 | Caro (USD 11+). H723 solo FS sin PHY externo; H7R3 con HS casi sin stock |
| AT32F405 / CH32V305 | Baratos y con USB HS, pero poca RAM y capturan bastante más lento |

## 4. Funciones propuestas (opción C)

| Función | Objetivo realista |
|---|---|
| Analizador lógico | 16 ch, 1,8–5 V, umbral según VREF, protegido, 100–160 MS/s |
| Osciloscopio | 2 ch (a verificar si pueden ser simultáneos), 10 bit, 20 MS/s, ~5 MHz, 1 MΩ, sondas ×1/×10, ±20 V |
| Generador | 1 salida ±5 V desde el DAC interno (velocidad a verificar) + cuadrada/PWM rápida |
| Fuente | 1 positiva programable 0,8–5 V; −5 V opcional |
| Casi gratis en firmware | UART-USB, maestro I2C/SPI, programador SWD (CMSIS-DAP), frecuencímetro, generador de patrones |
| Solo en software | decodificadores de protocolos, FFT, Bode (generador + scope), mediciones |

No tiene aislación: la masa es la de la PC (igual que el Analog Discovery). La punta aislada de `diff-probe` sería un buen accesorio.

```
sondas digitales ─ R serie + ESD ─ SN74LVC8T245 (VREF ajustable) ─ 16 bit ─┐
CH1/CH2 ─ atenuador ×1/×10 ─ buffer ─ ganancia y offset ─ HSADC ───────────┤
W1 ◄─ amplificador ±5 V ◄─ filtro ◄─ DAC ──────────────────────────────────┤ CH32H417 ─ USB ─ PC
V+ ◄─ regulador programable ───────────────────────────────────────────────┤
header: UART, I2C, SPI, SWD, PWM ──────────────────────────────────────────┘
```

## 5. Costo estimado (componentes, 1 unidad)

Estimación, no es un BOM cerrado.

| Bloque | A (RP2350B) | B (G474) | C (CH32H417) |
|---|---|---|---|
| Micro + memoria | 3 | 5 | 4 |
| Entradas digitales | 2 | 1 | 2 |
| Front-end analógico | 12 | 5 | 8 |
| Generador | 4 | 2 | 3 |
| Fuentes | 4 | 3 | 4 |
| Conectores, pasivos, varios | 5 | 4 | 5 |
| **Total** | **~30** | **~20** | **~26** |

Además: PCB de 4 capas (5 unidades), stencil, envío e impuestos. La primera tanda, con componentes para 2 placas, queda en el orden de **USD 100–150**.

Precios sueltos verificados: SN74LVC8T245 0,33; OPA2356 2,52; AD9288-80 10,54; MS9280 1,54; 3PD9708E (DAC 125 MS/s) 3,07; TLV3501 1,85; APS6404L (PSRAM 8 MB) 4,28.

**Mejora "Pro" (después):** AD9288 (2 ch, 8 bit, 80–100 MS/s, +USD 11–13) compartiendo el bus con el analizador mediante multiplexado.

## 6. Software en la PC

- **WaveForms (Digilent) no se puede usar:** solo funciona con hardware Digilent.
- **PulseView/sigrok:** sirve desde el primer día para el analizador (fork CH32H417). Como scope es incómodo, y las versiones oficiales están muy atrasadas (la última es de 2019).
- **App propia (recomendado):** Python + PySide6 + pyqtgraph, con paneles tipo WaveForms y reutilizando los decodificadores de sigrok.
- **Web (WebUSB):** sin instalar nada, pero solo Chrome/Edge.
- **Scopy:** posible si el equipo se presenta como dispositivo IIO (libtinyiiod). Es más rebuscado.
- **MATLAB:** un protocolo tipo SCPI por puerto serie USB y una clase en MATLAB (`serialport`) permiten controlarlo sin toolboxes extra.
- **Windows:** usar descriptores WinUSB para no instalar drivers.

## 7. Plan propuesto

0. **Validar (USD ~10 + envío):** comprar un WeAct V2, probarlo, compilar el firmware abierto de Q2H2 y medir la velocidad real. Si el chip resulta un dolor, pasar a la opción A.
1. **Placa rev. A:** micro, USB, 16 entradas digitales protegidas y todo lo analógico en un bloque separado.
2. **Osciloscopio y generador:** firmware y calibración. Simular el front-end en MATLAB.
3. **Programa unificado** y librería para MATLAB.

## 8. Cosas sin verificar

- Que el HSADC permita 2 canales simultáneos y la velocidad real del DAC del CH32H417: leer el manual antes de diseñar.
- Que el firmware de Q2H2 compile y rinda lo anunciado.
- El SN74LVC8T245 trabaja desde 1,65 V y pierde velocidad con tensiones bajas: confirmar en la hoja de datos que alcanza, o elegir otro traductor (para 1,2 V hace falta otro).

## 9. Si lo que querés es el instrumento ya

El Analog Discovery 3 con precio académico (USD 249) o el ADALM2000 son mejores que cualquier versión casera. En Argentina, según guías de terceros, el courier tiene franquicia de USD 400 por envío, hasta 5 por año (verificar en ARCA).

## Fuentes

- [Analog Discovery 3](https://digilent.com/blog/whats-different-with-the-analog-discovery-3/), [hoja de datos](https://files.digilent.com/datasheets/Analog-Discovery-3-Datasheet.pdf)
- [ADALM2000](https://www.analog.com/en/ADALM2000.html)
- [WeAct LA V2 (CNX)](https://www.cnx-software.com/2026/11/12/weact-logic-analyzer-v2-a-10-usb-3-0-logic-analyzer-board-compatible-with-sigrok-pulseview/), [repo](https://github.com/WeActStudio/WeActStudio.LogicAnalyzerV2)
- [CH32H417 (CNX)](https://www.cnx-software.com/2026/01/03/wch-ch32h417-dual-core-risc-v-mcu-offers-usb-3-0-500mb-s-uhsif-and-fast-ethernet-interfaces/)
- [SLogic 16U3](https://www.cnx-software.com/2025/11/12/69-sipeed-slogic16u3-low-cost-logic-analyzer-supports-3-2-gbps-bandwidth-150-protocols/), [SLogic Combo 8](https://www.dfrobot.com/product-2784.html)
- [DSLogic Plus](https://www.dreamsourcelab.com/shop/logic-analyzer/dslogic-plus/), [Saleae](https://store.saleae.com/products/logic-8)
- [Labrador](https://espotek.com/), [Flea-Scope](https://hackaday.io/project/192598-flea-scope-usb-oscilloscope-18-18-msps-webusb), [PSLab](https://us.pslab.io/), [Picotronix](https://www.cnx-software.com/2026/10/28/picotronix-modular-oscilloscope-and-logic-analyzer-features-two-raspberry-pi-pico-2-boards/)
- [RP2350 A4 y error E9](https://www.cnx-software.com/2025/07/29/raspberry-pi-rp2350-a4-stepping-fixes-e9-gpio-erratum-9-glitching-bugs-introduces-2mb-flash-variants/)
- [Soporte MATLAB para Analog Discovery](https://es.mathworks.com/sp_DADISCOVER), [Scopy](https://github.com/analogdevicesinc/scopy/releases)
- [Franquicia courier 2026](https://comprarenelexterior.com.ar/guias/impuestos-importacion-guia-completa/)
- [Tang Primer 20K](https://wiki.sipeed.com/hardware/en/tang/tang-primer-20k/primer-20k.html), [hoja de datos](https://dl.sipeed.com/fileList/TANG/Primer_20K/01_Specification/Sipeed%20Tang%20Primer%2020K%20Datasheet%20V1.0.pdf), [precio del módulo](https://www.aliexpress.com/i/3256804770050931.html)
- [openlogicbit](https://github.com/ultraembedded/openlogicbit), [sump2](https://github.com/blackmesalabs/sump2), [ScopeFun](https://www.scopefun.com/)

## 10. STM32 contra RP (11/12/2026)

Se decidió hacerlo con microcontrolador. Esta sección reemplaza la recomendación de la sección 1.

| | RP2350B | STM32G474 | STM32H723 | STM32H7R3 |
|---|---|---|---|---|
| Chip en el fab (USD) | 1,28 | 4–5 | 11–13 | ~11 (casi sin stock) |
| Analizador lógico | 16 ch, 100 MS/s (más con overclock) | ~20 MS/s | ~60 MS/s por PSSI (sin verificar; necesita reloj externo) | parecido (sin verificar) |
| ADC propio | 500 kS/s | 5 de 12 bit, 4 MS/s | 2 de 16 bit 3,6 MS/s + 1 de 12 bit 5 MS/s | 12 bit 5 MS/s |
| DAC | no | sí | sí | no |
| USB | 12 Mbit | 12 Mbit | 480 Mbit con USB3300 (USD 1,41) | 480 Mbit integrado |
| RAM | 520 KB | 128 KB | 564 KB | ~620 KB |

STM32 con PHY USB rápido integrado y stock: F723 (USD 20–25, casi todo BGA) y U5A5 (~USD 23). Descartados por precio.

**CH32H417 en QFN68:** la hoja de datos confirma un solo DAC. El autor de [un analizador con ese encapsulado](https://oshwhub.com/xljxlj/project_zlwgwauv) indica además que lo analógico y lo lógico comparten alimentación (con analógico activo, la lógica queda a 3,3 V) y que se muestrea un canal a la vez. Es bastante menos de lo supuesto en las secciones 3 y 4.

### Propuesta: RP2350B (revisión A3 o A4)

| Función | Objetivo |
|---|---|
| Analizador lógico | 16 ch, 100 MS/s, ~200.000 muestras, 1,8–5 V |
| Osciloscopio | 2 ch simultáneos, 8 bit, 35 MS/s (2× MS9280), ~7 MHz, ±20 V |
| Generador | 1 ch, DAC de 8 bit (3PD9708E), ±5 V, hasta unos MHz |
| Extras | fuente programable, UART/I2C/SPI, programador SWD |
| PC | USB 12 Mbit: captura a memoria y después envía |
| Componentes por unidad | ~USD 30 (estimado) |

Patas: 16 lógicas + 17 de los ADC + 9 del DAC = 42 de 48; quedan 6 para controlar el front-end.

## 11. ADC entrelazado (interleaved)

Sube la frecuencia de muestreo del **osciloscopio**. No cambia el analizador lógico (captura por GPIO/PIO, no usa el ADC) ni el ancho de banda analógico (lo fija el front-end). Requiere calibrar offset, ganancia y desfasaje entre conversores.

| Micro | Máximo entrelazado, ADC internos | RAM | Precio en el fab, USD (stock) |
|---|---|---|---|
| STM32F303 | 10,2 MS/s a 12 bit (2 ADC); 18 MS/s a 6 bit | 32–80 KB | RBT6 3,24 (170); VET6 6,55 (163) |
| STM32G474 | ~20 MS/s teórico (5 ADC escalonados por HRTIM), sin proyecto verificado | 128 KB | 4,05 |
| STM32F405 / F446 / F7 | 7,2 MS/s a 12 bit (3 ADC) | 128–256 KB | F405 6,75 (78); F446 9,96; F722 11,70 |
| STM32H723 / H743 | 7,2 MS/s a 16 bit; 10 MS/s a 14 bit (2 ADC) | 564 KB–1 MB | H723 11,37; H743 12,03 |
| STM32L476 | ~9–10 MS/s (2 ADC) | 128 KB | no cotizado |
| STM32H563 | ~10 MS/s (extrapolado de 5 MS/s por ADC) | 640 KB | 9,75 (1969) |
| STM32U5 | 2,5 MS/s por ADC; entrelazado sin dato | hasta 2,5 MB | U5A5 22,70 |
| AT32F435 (Artery) | ~14–16 MS/s a 12 bit (3 ADC), cálculo propio | 384–512 KB | CGU7 3,33 (912) |
| RP2350 | no puede: un solo ADC de 500 kS/s | 520 KB | 1,28 |
| RP2350 + 2× MS9280 | ~70 MS/s en 1 canal, 35 MS/s en 2 | 520 KB | 1,28 + 2× 1,54 |

Recomendación: mantener RP2350B con los dos ADC externos que ya tiene la especificación de la sección 10 y sumar un conmutador para que CH1 entre a ambos, con relojes en contrafase (un pin más: 43 de 48). El caudal a RAM es el mismo que con dos canales.

El AT32F435 es la alternativa si se prefiere un solo chip sin ADC externos; solo tiene USB 12 Mbit y no investigué a qué velocidad captura como analizador lógico.

Fuentes: [AN4195](https://www.st.com/resource/en/application_note/an4195-stm32f30x-adc-modes-and-application-stmicroelectronics.pdf), [ejemplo 18 MS/s de ST](https://github.com/STMicroelectronics/STM32CubeF3/blob/master/Projects/STM32303E_EVAL/Examples/ADC/ADC_DualMode_18Msps/readme.txt), [hilo G474](https://community.st.com/t5/stm32-mcus-products/stm32g474-high-speed-adc-dac/td-p/811242), [osciloscopio F429](https://www.github.com/mmahdim/STM32F4-Scope), [AN5354](https://www.st.com/resource/en/application_note/an5354-getting-started-with-the-stm32h7-series-mcu-16bit-adc-stmicroelectronics.pdf), [datasheet L476](https://www.st.com/resource/en/datasheet/stm32l476je.pdf), [datasheet H563](https://www.mouser.com/pdfDocs/stm32h562ai.pdf), [datasheet U5A5](https://www.st.com/resource/en/datasheet/stm32u5a5aj.pdf), datasheet AT32F435 V2.12 y nota AN0093 de Artery. Precios consultados el 2026-12-11.
