# instrumento: especificación del esquemático (rev A)

RP2350B con ADC, front-end analógico y DAC externos. Se va a pedir al fab con ensamblado (o los componentes sueltos), así que **todo símbolo lleva el campo `MPN`** con una pieza con stock en el fab.

## Objetivos

| Función | Objetivo |
|---|---|
| Analizador lógico | 16 canales, 100 MS/s (PIO hasta 150; más con overclock), 1,8–5 V; los dos bancos de 8 pueden ser salida |
| Osciloscopio | 2 canales, 8 bit, 35 MS/s; 1 canal a 70 MS/s entrelazado; modo ÷20: ±20 / ±10 / ±5 / ±2 V, 1 MΩ; modo ÷2: ±2 / ±1 / ±0,5 / ±0,2 V, ~2 MΩ (DIP por canal) |
| Generador | 1 salida, 8 bit, ±4,5 V, 50 Ω, hasta unos MHz |
| Extras | trigger analógico por hardware, fuente V+ 1,8 / 2,5 / 3,3 / 4,0 V, USB-C (12 Mbit) |

## Mapa de GPIO (acordado con el firmware; avisar antes de cambiarlo)

| GPIO | Señal |
|---|---|
| 0–15 | LA0–LA15 (se puede permutar solo dentro de cada banco, 0–7 y 8–15, nunca entre bancos) |
| 16–23 | ADC1 D9…D2 (GPIO16 = D9 = MSB; los buses salen derechos en la placa; el firmware invierte los bits, `ADC_BITS_REVERSED`) |
| 24–31 | ADC2 D9…D2 (GPIO24 = D9) |
| 32–39 | DAC DB0–DB7 (en orden) |
| 40 | reloj del DAC |
| 41 | TRIG1 (comparador CH1) |
| 42, 43 | reloj ADC1, reloj ADC2 |
| 44, 45 | I2C0 SDA, SCL (pull-up 2,2 kΩ) |
| 46 | TRIG2 (comparador CH2) |
| 47 | 0 Ω a un divisor de VREF (100 k / 120 k, con 100 nF a GND en el nodo, montado) o 0 Ω a CS de la PSRAM (DNP) |

## Expansor I2C: XL9535 (compatible con TCA9535; dirección 0x20, 3V3)

Al arrancar sus pines son entradas, así que las resistencias fijan el estado seguro.

| Bit | Señal | Resistencia |
|---|---|---|
| P00, P01 | CH1_G0, CH1_G1 | 10 k a GND (00 = ×1: ±20 V en ÷20, ±2 V en ÷2) |
| P02, P03 | CH2_G0, CH2_G1 | 10 k a GND |
| P04 | ILV_SEL (1 = ADC2 mira CH1) | 10 k a GND |
| P05, P06 | VSUP_S0, VSUP_S1 | 10 k a GND |
| P07 | VSUP_EN (a EN del LDO por 10 k; ver "Medición de V+") | 100 k a GND en el nodo EN (no 10 k: con 10 k en serie dejaría EN en 1,65 V y P17 leería siempre bajo) |
| P10 | LA_DIR_L (canales 0–7) | 10 k a VIO (entrada) |
| P11 | LA_OE_L# | 10 k a VIO (deshabilitado) |
| P12 | LA_DIR_H (canales 8–15) | 10 k a VIO |
| P13 | LA_OE_H# | 10 k a VIO |
| P14, P15 | LED de estado, LED de captura | LED + 1 k a GND |
| P16 | DAC_SLEEP (alto = DAC apagado) | 10 k a 3V3A (arranca apagado) |
| P17 | VSUP_EN_RD (entrada: lee el nodo EN del LDO; bajo = V+ apagada por firmware o por sobrecorriente) | |

DIR y OE# del 74LVC8T245 se referencian a VCCA (= VIO), por eso van con pull-up a VIO y el expansor solo los baja o los suelta.

## DAC I2C: MCP4728 (dirección 0x60, 3V3A, referencia interna 2,048 V)

A = OFFS1, B = OFFS2, C = THR1, D = THR2. LDAC a GND. 100 nF en cada salida de offset y umbral (1 kΩ en serie antes del capacitor).

## Analizador lógico

Por cada línea: conector → ESD (TPD4E05U06, junto al conector) → 220 Ω → lado A del SN74LVC8T245PWR → lado B → 220 Ω → GPIO. 100 kΩ a GND del lado A. Dos integrados: VCCA = VIO, VCCB = 3V3, desacople en ambos.

- **VIO:** jumper 1×3 (JP501): 3V3 – VIO – VREF (por defecto 3V3). 100 k de VIO a GND.
- **Dos tiras de pines 2×5 (2,54 mm), una por banco:** J501 = "LA 0-7" (banco A, U506, DIR = LA_DIR_L) y J502 = "LA 8-15" (banco B, U507, DIR = LA_DIR_H). Pines 1, 2, 3, 4 = LA n, n+1, n+2, n+3; 5 y 6 = GND; 7, 8, 9, 10 = LA n+4 … n+7 (n = 0 o 8). Cada pin lleva su ESD (TPD4E05U06) y su 220 Ω como antes; la fila inferior es impar (pin 1 = cuadrado). Serigrafía: sobre cada columna el número de LA de la fila inferior, la fila superior es ese número +1 (rótulos "+0" / "+1" al costado de cada fila), "GND" en la columna central, y el título "LA 0-7" / "LA 8-15".
- **Alimentación aparte: J503 (1×4, "ALIM"):** 1 VREF, 2 V+, 3 +5V, 4 GND. Los ESD de VREF y V+ siguen.
- **LED de dirección (uno por banco, D501 = banco A, D502 = banco B), rojo 0603:** +3V3 → 1 kΩ (R506 / R507) → LED → línea DIR del 74LVC8T245. **Encendido = SALIDA** (DIR = 0, el integrado manda del lado B al A); apagado = ENTRADA (DIR = 1). Rótulo "OUT" junto a cada LED. Sin transistor ni buffer: con 3,3 V y un LED rojo (~1,9 V) la corriente es ~1,3 mA, que el expansor (XL9535, push-pull) o el GPIO que maneja DIR baja sin problema, y a DIR = 1 el LED tiene 0 V y no carga la línea. El LED cuelga de +3V3, no de VIO, así que no depende del jumper: con VIO = 1,8 V (o menos) la entrada DIR del 74LVC8T245 (referida a VCCA = VIO, V_IL = 0,35·VCCA = 0,63 V) sigue viendo ≤ 0,1 V con el LED encendido y 3,3 V (tolerado: entradas de 5,5 V) con el LED apagado. Mapa de GPIO y de bits del expansor sin cambios.

## Canal analógico (igual para CH1 y CH2)

1. BNC KH-BNC50-3511 → acople AC/DC: 100 nF / 100 V en serie, puenteado por la posición 1 del DIP SWx01 (ON = DC).
2. Divisor compensado: R1 = 2 × 475 k en serie (1206; el 953 k casi no tiene stock en el fab) con C1 = 10 pF C0G 100 V en paralelo; R2 = 49,9 k con C2 = 180 pF C0G (más un capacitor DNP en paralelo para ajustar) hasta el nodo MID; de MID a GND, R3 = 2 × 475 k (1206) con C3 = 10 pF C0G 100 V en paralelo.
   - **Atenuación conmutable** con la posición 2 del DIP (cortocircuita MID a GND): ON = ÷20 (Zin 1 MΩ, como antes); OFF = ÷1,95 (Zin 1,95 MΩ). Rangos en ÷2: ±2 / ±1 / ±0,5 / ±0,2 V para ×1 / ×2 / ×4 / ×10. El micro no lee la posición: el usuario elige el modo en el software.
   - **DIP:** USAKRO DSHP-02-R (C7428604), 2 posiciones SPST, 50 VDC, 100 mA, aislación 100 MΩ, actuador empotrado (se mueve con una punta). Posición 1 = pines 1–4, posición 2 = pines 2–3. Footprint estándar `SW_DIP_SPSTx02_Slide_KingTek_DSHP02TS_W7.62mm_P1.27mm` (mismo land pattern). Va detrás del BNC, con la leyenda "1:AC/DC ON=DC / 2:÷20/÷2 ON=÷20".
   - **Compensación (valores nominales, sin parásitos):** C1·R1 = 9,5 µs. En ÷20, R2·C2 = 8,98 µs (con C104 de ajuste se llega a 9,5). En ÷2, DC = 0,5128 y alta frecuencia C1/(C1 + C2∥serie C3) = 0,5136: compensado (error 0,2 %).
   - **Con la capacidad de entrada real** (Cin ≈ 4 pF entre BAV199, AiP8072 y pista, en el nodo atenuado): en ÷20 suma a C2 (184 pF; C104 ≈ 6,8 pF la corrige). En ÷2 queda en paralelo con toda la pata de abajo y la ganancia en alta frecuencia baja a ~0,43 (≈17 % subcompensado: flancos redondeados). C3 solo actúa en ÷2, así que se ajusta aparte: con Cin = 4 pF, C3 ≈ 5,6 pF compensa. Elegir C3 (y C104) midiendo con una cuadrada de 1 kHz.
3. Protección: BAV199 del nodo a +5VA y −5VA.
4. **AiP8072SA8** (±5VA; máximo ±6 V; alternativa por stock: LTA6042XS8/R8, C18211641, mismo footprint), mitad A: buffer unitario.
5. Mitad B: ganancia programable no inversora. Escalera desde la salida a GND: 499 → 249 → 150 → 100 Ω (E96, 1 %).
6. **CD74HC4051PWR** (VCC = 3V3A, VEE = −5VA, E# y S2 a GND): A0 = salida (×1), A1 = ×2, A2 = ×4, A3 = ×10; común → entrada inversora. S0 = CHx_G0, S1 = CHx_G1. A4–A7 a GND. **A0 se conecta a la salida a través de 1 kΩ**: la salida del PGA llega a ±4,8 V y el 4051 solo admite entradas entre VEE y VCC (3,3 V) + 0,5 V; el 1 k limita la corriente por los diodos internos a ~1,5 mA (máximo absoluto ±20 mA). Está dentro del lazo de realimentación, así que no agrega error de ganancia.
7. Desplazador de nivel inversor: **RS8752XM** (3V3A), Rin = Rf = 1 k (footprint DNP para Cf), entrada + = OFFSx. `V_ADC = 2·OFFSx − V_PGA`; nominal OFFS = 0,5 V. La señal queda invertida (lo corrige el software).
8. A ADC1: salida CH1 → 33 Ω → AIN, con 22 pF a GND.
9. A ADC2: **SN74LVC1G3157** (3V3A) elige entre salida CH2 (ILV_SEL = 0) y salida CH1 (ILV_SEL = 1) → 33 Ω → AIN, con 22 pF. Verificar el pinout del símbolo contra la hoja de datos.

**Trigger:** un AiP3202SA8 (3V3A). Por canal: entrada − = salida del desplazador, entrada + = THRx, salida → TRIGx. La salida es alta cuando la señal de entrada supera el nivel.

**Protección en ÷2:** el nodo atenuado sigue limitado por la BAV199 a ±5,x V (entrada ~±10 V antes de recortar); arriba de eso la corriente la limita R1 (950 k). El DIP aguanta 50 VDC.

**Autocalibración:** header 1×3: CH1 – W1 – CH2 (jumper a un lado o al otro).

## ADC: 2 × MS9280 (SSOP-28)

Modo de 2 V, referencia interna: AIN 0–2 V.

| Pin | Conexión |
|---|---|
| AVDD 28 | 3V3A (100 nF + 10 µF) |
| DRVDD 2 | 3V3 (100 nF) |
| AVSS 1, DRVSS 14 | GND |
| MODE 23 | AVDD |
| REFSENSE 18 | GND |
| REFTS 21 | VREF 26 |
| REFBS 25 | GND |
| VREF 26 | 1 µF + 100 nF a GND |
| REFTF 22, REFBF 24 | 100 nF + 10 µF entre sí; 100 nF de cada uno a GND |
| THREE_STATE 16, STBY 17, CLAMP 19, CLAMPIN 20 | GND |
| CLK 15 | GPIO por 33 Ω |
| D2–D9 | GPIO. D0, D1 y OTR sin conectar |

## Generador: MS9708 (TSSOP-28)

DB0 (pin 8) = GPIO32 … DB7 (pin 1) = GPIO39. CLOCK = GPIO40 por 33 Ω. SLEEP (pin 15; activo en alto según la hoja de datos, con pull-down interno) = DAC_SLEEP del expansor, con 10 k a 3V3A: el DAC arranca apagado y W1 queda en 0 V hasta que el firmware lo habilita (despierta en ~3,25 ms con 100 nF en COMP2). REFLO, ACOM, DCOM a GND. Los pines NC (9–14 y 25) también a GND: la hoja de datos del MS9708 lo exige. REFIO 100 nF a GND. FSADJ 1,91 kΩ a GND (20 mA). COMP1 100 nF a AVDD; COMP2 100 nF a GND. AVDD = 3V3A, DVDD = 3V3. IOUTA e IOUTB con 49,9 Ω a GND.

Salida: LMH6643MMX (±5VA) como amplificador diferencial: IOUTA → 1 k → (+), IOUTB → 1 k → (−); 4,53 k ∥ 3,3 pF de (+) a GND y de (−) a la salida. Salida → 49,9 Ω 1 % en 2010 (750 mW, R709) → BNC W1, con BAV199 a ±5VA del lado del conector. La otra mitad del operacional: (+) a GND, seguidor.

## Alimentación

| Riel | Cómo |
|---|---|
| +5V | USB-C → PTC ~0,75 A → ferrite FB401 (HCB2012KF-601T20, 0805, 600 Ω a 100 MHz) |
| +3V3 | AP2112K-3.3 desde +5V |
| +3V3A | segundo AP2112K-3.3 desde +5V |
| +5VA | ferrite desde +5V |
| −5VA | LM2776DBVR desde +5V → ferrite |
| V+ | TLV75801PDBVR desde +5V, EN = nodo VSUP_EN_RD (ver "Medición de V+"). Divisor de FB tomado DESPUÉS del shunt (compensa su caída): 22 k arriba, 9,76 k a GND; con 2N7002 se suman en paralelo 16,9 k (S0) y 8,06 k (S1) → 1,8 / 2,5 / 3,3 / 4,0 V |

## Medición de V+: INA226 (dirección 0x40, 3V3)

- INA226AIDGSR (C49851), A0 y A1 a GND, 100 nF en VS.
- Shunt de 0,2 Ω 1 % 0805 entre la salida del LDO y el pin V+ (lado alto). IN+ del lado del LDO, IN− y VBUS del lado de V+ (lectura de la tensión real). Rango ±81,92 mV → ~410 mA, 12,5 µA por cuenta.
- La V+ entrega como máximo unos 200 mA: el USB da 500 mA y la placa usa ~300 mA. El LDO limita por su cuenta a ~500 mA o más.
- Corte por hardware: ALERT (open-drain) va directo al nodo EN del TLV75801. VSUP_EN (P07) llega a ese nodo por 10 k, así que ALERT bajo apaga la V+ aunque el firmware la tenga habilitada. Firmware: alerta por sobrecorriente con latch; el límite se elige por registro. Tiempo estimado ~0,3 ms (dos conversiones de 140 µs).
- P17 del expansor lee ese mismo nodo (red VSUP_EN_RD). Con 10 k en serie y 100 k a GND, el nodo queda en ~3,0 V con VSUP_EN alto (VIH del XL9535 = 0,7·VCC = 2,31 V) y por debajo de 0,1 V con ALERT activo.
- Capacitor de 1 µF en la salida del LDO (antes del shunt) y 1 µF en V+ (después).

## RP2350B y USB

Seguir la guía "Hardware design with RP2350" de Raspberry Pi para el QFN80: RP2350B (revisión A3/A4), flash P25Q16H de 2 MB (SOP-8 150 mil), cristal ABM8-272-T3 con 2 × 15 pF y 1 k en XOUT, inductor AOTA-B201610S3R3-101-T (**respetar la polaridad**), 33 Ω + 4,7 µF en VREG_AVDD, un desacople por pin de alimentación. Botón BOOTSEL (1 k a QSPI_SS), botón RUN (a GND por 1 k, sin pull-up externo, como en la guía), header SWD (SWCLK, GND, SWDIO). PSRAM APS6404L-3SQR-SN **DNP** en el bus QSPI, con 10 k de pull-up en CS.

USB-C TYPE-C-31-M-12: CC1 y CC2 con 5,1 k a GND, USBLC6-2SC6, 27 Ω en serie en D+ y D−.

Test points (pads sin pieza): GND, +5V, +3V3, +3V3A, ±5VA, DVDD, V+, las dos entradas de ADC. LED de encendido en +3V3.

## Fuera de esta revisión

Acople AC/DC por software, aislación, USB de alta velocidad, layout (después del esquemático: 4 capas).

## Costo estimado de componentes

USD ~18 en componentes y ~22 la placa armada (estimado del hilo de BOM; sin setup fee ni compras mínimas). Objetivo: menos de USD 25.

## Ubicación y ruteo por bloques funcionales (placa de 100 × 100 mm)

Todo SMD en la cara superior (F.Cu); el ruteo está avanzado pero **no terminado** (ver "Pendiente de ruteo"). Origen arriba a la izquierda, x a la derecha, y hacia abajo. Scripts en `extra/scripts/pcb/` (`blocklay.py`, `apply_layout.py`, `place_refs.py`, `drcsum.sh`, `render2d.py`), aplicados por IPC.

- **Contorno:** 100 × 100 mm con esquinas redondeadas de 5 mm y **4 agujeros no metalizados M3 de 3,2 mm** (H1–H4) en (4, 4), (96, 4), (4, 96), (96, 96). Libres de piezas y de cobre en un radio de 4,6 mm. Marcados "no en esquemático" y fuera de BOM y de posiciones.
- **Flujo:** analógico a la izquierda y arriba (BNC J101, J201, J701 sobre el borde izquierdo; filas CH1 y CH2 detrás de cada BNC), ADC y disparo en el lado derecho de esas filas, MCU en el centro-derecha (U301 en 66,9; 66,2), USB-C J301 en el borde derecho (97,3; 47,3), generador abajo a la izquierda, alimentación abajo a la izquierda y centro, analizador lógico en el borde inferior (tiras J501/J502 y J503 a lo largo del borde, JP501 y J302 SWD en la misma línea).
- **Bloques (nombres de los grupos de diseño; sin Groups de KiCad):** CH1, CH2, ADC1, ADC2, Trigger, Generador, MCU, Expansor, USB-C, Alimentación, Analizador.
- **Capas (4):** F.Cu = piezas, señales analógicas y señales rápidas; In1 = GND entero sin cortes; In2 = pour de +3V3 en toda la placa (zona `3V3_In2`; el resto de las alimentaciones va por pista); B.Cu = señales digitales lentas y buses largos.
- **Reglas aplicadas:** señales de 0,2 mm (pares USB con ancho 0,2 y separación 0,15 mm), alimentación de 0,4 mm donde cupo (0,2–0,4 donde la geometría lo obligó), vías 0,6/0,3 mm, vías de masa y de +3V3 al lado de cada pad de desacople (254 vías; ~49 pads sin lugar para la vía), buses LA/ADC/DAC en paralelo, sin cruces y sin vías cuando se pudo, ninguna pista digital por la zona analógica.
- **Excepciones y decisiones:** ADC1 va en B.Cu (sus 8 bits y el reloj), por falta de lugar en F.Cu entre el front-end y el MCU. Cristal reemplazado por oscilador activo de 12 MHz YXC OT7EL89CJI en XIN (XOUT sin conectar). C305 a 3,6 mm de su pin. Pares USB: D+ ≈ 55,0 mm y D− ≈ 60,8 mm (desfasaje ≈ 5,8 mm; a 12 Mbit/s no importa). Flash QSPI: SCLK 29,1; SS 23,8; SD0 29,8; SD1 28,2; SD2 26,4; SD3 33,2 mm. Líneas largas: reloj ADC1 54 mm, ILV_SEL 68 mm, LA_DIR 66 mm, G0/G1 del PGA 72–79 mm.
- **Serigrafía:** referencias a 1,0 mm / 0,15 mm en F.SilkS donde caben dentro de la placa sin pisar pads ni otros rótulos; el resto en F.Fab (`place_refs.py`). Rótulos: "LA 0-7", "LA 8-15", números de pin, "ALIM / VREF / V+ / +5V / GND", "OUT" junto a cada LED de dirección.
- **USB-C:** modelo 3D alineado con los pads; el conector sobresale 1,0 mm del borde (suposición; comprobar con el STEP del fab).
- **Modelos 3D:** todas las huellas con modelo salvo los 4 agujeros.
- **DRC con paridad:** 0 violaciones eléctricas (sin cortos, sin distancias, sin pistas colgadas) y 0 diferencias de paridad. Quedan **58 conexiones sin rutear** (los "unconnected" de abajo) y advertencias de serigrafía y 199 `lib_footprint_mismatch` (huellas del proyecto distintas a la librería de KiCad, sin efecto).
- **Stackup:** pendiente de seleccionar a mano JLC04161H-7628 en Configuración de la placa (la API de KiCad no permite fijarlo).
- **Imágenes:** `boards/instrumento/render/` (F.Cu, B.Cu, In1.Cu, In2.Cu, `3d_top.png`, `3d_iso.png`).

### Pendiente de ruteo (58 conexiones)

- **Rieles analógicos y +5V:** cerrados. Los pads de +5VA, -5VA, +3V3A, VIO, VREF y +5V se unen con vías a In2 y pistas de 0,3 a 0,4 mm en In2 (la zona `3V3_In2` se recorta alrededor); la zona se quitó un momento para rutear y se restauró.
- **Rieles que faltan:** V+ en U505.2 (el pin queda tapado por la pista de VREF del pin 1 y las de GND), DVDD (pines 10 y 51 del MCU, C315 y TP405), GND (20 pads sin lugar para su vía) y +3V3 (11 pads).
- **Señales:** I2C SDA (2 pads) y SCL (4), TRIG1, TRIG2, GPIO47 (2), CH1_OUT (3), CH2_OUT (1), VBUS (1), VSUP_EN_RD (1) y los últimos saltos de LA0_J, LA5_J, LA6_J, LA7_J, LA12_J y LA14_A.
- **Causa:** el lado oeste del MCU (pines 49 a 60, paso de 0,4 mm) no tiene salida con R309–R311 y C310 donde están: con pistas de 0,2 mm y vías de 0,6 mm no entra el abanico. Hay que mover esas cuatro piezas (por ejemplo al norte o sur del MCU) o reasignar GPIO47, TRIG1, TRIG2 e I2C, lo que cambia `board.h`.
- **Rutas largas por In2:** los enlaces de +3V3A y +5VA rodean obstáculos y llegan a 25 mm; funcionan pero conviene acortarlos moviendo las vías de los desacoples.

## Restricciones de layout

- 4 capas, como máximo 100 × 100 mm (por encima, el PCB cuesta varias veces más). Contorno actual: 100 × 100 mm.
- Todos los componentes SMD de un solo lado (ensamblado economic del fab). Los BNC y headers pasantes se sueldan a mano o se aceptan como THT del fab.
- Test points como pads sin pieza.
- Ningún pasivo menor que 0603 (pedido del usuario, 2026-12-11). Los que eran 0402 pasaron a 0603: 100 nF de desacople del RP2350B (CC0603KRX7R9BB104, 50 V X7R), 4,7 µF (CL10A475KO8NNNC, 16 V X5R: más capacidad efectiva a 3,3 V que el 0402 de 10 V) y los 33 Ω de los relojes (0603WAF330JT5E).
- Modelos 3D de las piezas sin modelo en la librería de KiCad (USB-C, pulsadores, RP2350B, BNC, inductor) en `instrumento.3dshapes/`, STEP del catálogo del fab alineados por pads; los puntos de prueba usan un disco .wrl generado.
- **Plan de capas y zonas (vale para toda la placa):**
  - In1.Cu: GND entero, sin cortes, ranuras ni pistas.
  - In2.Cu: alimentaciones por zonas (+3V3, +3V3A, ±5VA, +5V), ordenadas para poder extenderlas. Mientras tanto, pistas de 0,4 mm o más.
  - El borde de los BNC es el lado analógico. CH1 y CH2 van detrás de su BNC, en línea. Los ADC quedan entre lo analógico y el RP2350: entradas hacia el front-end, salidas digitales hacia el micro. Analizador lógico y USB/alimentación en otros bordes.
  - Ninguna pista digital cruza la zona analógica, ni en F.Cu ni en B.Cu.
  - Señales analógicas en F.Cu sobre el plano GND de In1, cortas. El nodo de 1 MΩ (divisor y entrada + del buffer) lo más corto posible, sin cobre en F.Cu debajo del divisor y sin pistas cerca.
  - Pour de F.Cu (si lo hay): GND, sin pasar debajo de pasivos, diodos, cristales ni LEDs; cosido a In1 con vías de 0,6/0,3 mm.
  - Desacoples pegados a cada pin de alimentación, con su vía de masa al lado del pad.
  - Señales de 0,2 mm, alimentación de 0,4 mm o más, vías de 0,6/0,3 mm.
  - LM2776 y cualquier fuente conmutada lejos del front-end (para cuando se ubique la alimentación).
