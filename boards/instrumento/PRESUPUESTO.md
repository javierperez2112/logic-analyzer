# instrumento: BOM y presupuesto (rev A)

Fecha: 11/12/2026. Fuente: BOM exportado de `instrumento.kicad_sch`, con precios del stock del fab de ese día, para una tanda de 5 placas. Los precios cambian.
Detalle por línea: `mfg/instrumento/BOM_instrumento.csv` (generado; no editar a mano).

## Total por placa (objetivo: menos de USD 25)

| Concepto | USD |
|---|---|
| Componentes (243 piezas montadas, 70 tipos) | 21,01 |
| PCB de 4 capas, hasta 100 × 100 mm (**estimado, sin cotizar**) | 1,50 |
| Soldado SMD (935 puntos a 0,0016) | 1,50 |
| Soldado de BNC y headers (49 puntos a 0,0164) | 0,80 |
| **Total** | **24,81** |

## Componentes por bloque

| Bloque | USD |
|---|---|
| Canal 1 (BNC incluido) | 2,65 |
| Canal 2 (BNC incluido) | 2,65 |
| Microcontrolador, flash y USB | 3,33 |
| Alimentación | 1,97 |
| Analizador lógico | 1,32 |
| ADC, trigger y referencias | 5,54 |
| Generador (BNC incluido) | 3,56 |

## Lo que más pesa

| Pieza | Cant. | USD por placa |
|---|---|---|
| MS9280 | 2 | 2,61 |
| MCP4728-E/UN | 1 | 2,35 |
| KH-BNC50-3511 | 3 | 2,33 |
| MS9708 | 1 | 1,70 |
| DSHP-02-R | 2 | 1,37 |
| RP2350B | 1 | 1,28 |
| LMH6643MMX/NOPB | 1 | 0,95 |
| RS8752XM | 2 | 0,78 |
| AiP8072SA8.TR | 2 | 0,76 |
| LM2776DBVR | 1 | 0,68 |
| INA226AIDGSR | 1 | 0,66 |
| SN74LVC8T245PWR | 2 | 0,66 |
| OT7EL89CJI-111YLC-12M | 1 | 0,58 |
| CD74HC4051PWR | 2 | 0,57 |
| XL9535 | 1 | 0,53 |
| TPD4E05U06DQAR | 5 | 0,36 |
| AOTA-B201610S3R3-101-T | 1 | 0,30 |
| AiP3202SA8.TR | 1 | 0,29 |
| CC0603KRX7R9BB104 | 57 | 0,29 |
| AP2112K-3.3TRG1 | 2 | 0,22 |
| TYPE-C-31-M-12 | 1 | 0,19 |
| P25Q16H-SSH-IR | 1 | 0,16 |
| Todo lo demás (pasivos, protecciones, conectores chicos) | | 1,37 |

## Cargos fijos por pedido (no incluidos en el total)

| Cargo | USD |
|---|---|
| Setup del armado | 8,18 |
| Stencil | 1,53 |
| Soldado a mano (BNC y headers), una vez | 3,58 |
| Carga de piezas "extendidas": 41 tipos SMD a 3,07 | 125,87 |
| **Total fijo** | **~139,16** |

Sin envío ni impuestos de importación. Con 5 placas armadas el pedido queda en ~USD 263 (124 de placas + 139 fijos), o sea ~USD 53 por placa. El cargo fijo pesa menos cuantas más placas se pidan.

Si comprás las piezas y las soldás vos, no hay cargos de armado: quedan ~USD 22 por placa (componentes y PCB), más las compras mínimas. El RP2350B (QFN80, con pad central) y los integrados de paso fino piden stencil y aire caliente o plancha.

## Sin montar (DNP)

| Pieza | Para qué | Si se monta |
|---|---|---|
| U304 APS6404L-3SQR-SN (8 MB) + C319 + R320 | RAM externa; usa GPIO47 (se pierde la lectura de VREF) | +3,8 a 4,3 por placa: pasa de 25 |
| C104, C204, C105, C205 (10 pF) | ajuste de la compensación del atenuador | centavos |

## Stock a vigilar (11/12/2026)

| Pieza | Stock | Placas | Alternativa |
|---|---|---|---|
| AiP8072SA8.TR | 48 | 24 | LTA6042XS8/R8 (C18211641), mismo footprint, ~+2,5 por placa |
| AOTA-B201610S3R3-101-T (inductor del RP2350) | 121 (el 10/12 había 570) | 121 | conviene comprarlo pronto |
| SN74LVC1G3157DBVR | 1559 | 1559 | – |
| CL10C181JB8NNNC (180 pF) | 1764 | 882 | – |

## Cambios que bajaron el costo (ya aplicados)

La especificación original daba ~USD 32 por placa.

| Antes | Ahora | Ahorro aprox. USD |
|---|---|---|
| 3 × OPA2810 | 2 × AiP8072 + LMH6643 | 5,8 |
| W25Q32 (4 MB, fin de vida) | P25Q16H (2 MB) | 1,3 |
| TCA9535 | XL9535 | 0,9 |
| TLV3202 | AiP3202 | 0,7 |
| ESD, regulador y operacional chicos | equivalentes | 0,8 |

Correcciones de valor nominal, también aplicadas: FB401 pasó a una ferrita de 2 A (HCB2012KF-601T20) y R709 a 49,9 Ω en 2010 de 750 mW (FRC2010F49R9TS).

Agregado después: medición de la corriente de V+ (INA226 + shunt de 0,2 Ω + pasivos), +USD 0,73 por placa y +6,14 de cargo fijo (2 tipos extendidos más). Está incluida en el total.

Cambio en el canal analógico: los 2 jumpers AC/DC pasaron a 2 llaves DIP SMD (DSHP-02-R), con 4 resistencias de 475 k y 2 capacitores de 10 pF más: +USD 1,34 por placa y +3,07 de cargo fijo. Está incluido en el total.

Cambio en el analizador lógico: el header 2×12 se reemplazó por 2 tiras 2×5 (LA0–7 y LA8–15), un header 1×4 de alimentación y 2 LED de dirección con su resistencia: ver el CSV.

Reloj: el cristal pasivo (ABM8-272-T3) se reemplazó por un oscilador activo de 12 MHz (OT7EL89CJI-111YLC-12M, ±20 ppm) con 100 nF y 1 µF de desacople, +USD 0,18 por placa. Alternativa descartada: cristal TKD 2520 SX25Y012000BC1T001.

Efecto en las prestaciones (por hoja de datos, sin medir): ancho de banda en ±2 V ~6 MHz en vez de ~7; seno a amplitud máxima del generador hasta ~4 MHz.

## Para bajar más, si hiciera falta

- Llaves DIP (1,37 las dos): hay equivalentes de paso 1,27 mm a ~0,38 cada una (por ejemplo ZX-1.27BM-2PSMD, C7462922), pero son de 24 V en vez de 50 V y hay que verificar el footprint. Ahorro ~0,6 por placa.
- MCP4728 (2,35): no encontré un DAC I2C de 4 canales más barato. Un microcontrolador chico que haga de expansor y DAC ahorraría ~3, a cambio de un segundo firmware.
- MS9708 (1,70): un DAC R-2R con resistencias ahorra ~1,6 y pierde precisión.
