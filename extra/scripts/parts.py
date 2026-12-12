"""Part table: key -> (value, footprint, MPN, manufacturer, LCSC code).
Every placed symbol takes its fields from here, so a part swap is one line."""

RES = 'Resistor_SMD:R_0603_1608Metric'
RES0402 = 'Resistor_SMD:R_0402_1005Metric'
RES1206 = 'Resistor_SMD:R_1206_3216Metric'
CAP = 'Capacitor_SMD:C_0603_1608Metric'
CAP0402 = 'Capacitor_SMD:C_0402_1005Metric'
CAP0805 = 'Capacitor_SMD:C_0805_2012Metric'
UR = 'UNI-ROYAL(Uniroyal Elec)'
SAM = 'Samsung Electro-Mechanics'

P = {
    # ---- resistors 0603 1 %
    'R0':    ('0R',    RES, '0603WAF0000T5E', UR, 'C21189'),
    'R27':   ('27R',   RES, '0603WAF270JT5E', UR, 'C25190'),
    'R33':   ('33R',   RES, '0603WAF330JT5E', UR, 'C23140'),
    'R33s':  ('33R',   RES, '0603WAF330JT5E', UR, 'C23140'),  # antes 0402: nada menor que 0603
    'R49R9': ('49R9',  RES, '0603WAF499JT5E', UR, 'C23185'),
    # salida del generador: ~400 mW con la salida en corto (750 mW)
    'R49R9P': ('49R9', 'Resistor_SMD:R_2010_5025Metric', 'FRC2010F49R9TS', 'FOJAN', 'C7467405'),
    'R0R2':  ('0R2', 'Resistor_SMD:R_0805_2012Metric', 'WW08WR200FTL', 'Walsin Tech Corp', 'C171371'),
    'R100':  ('100R',  RES, '0603WAF1000T5E', UR, 'C22775'),
    'R150':  ('150R',  RES, '0603WAF1500T5E', UR, 'C22808'),
    'R249':  ('249R',  RES, '0603WAF2490T5E', UR, 'C22919'),
    'R499':  ('499R',  RES, '0603WAF4990T5E', UR, 'C23065'),
    'R1k':   ('1k',    RES, '0603WAF1001T5E', UR, 'C21190'),
    'R1k91': ('1k91',  RES, '0603WAF1911T5E', UR, 'C22853'),
    'R2k2':  ('2k2',   RES, '0603WAF2201T5E', UR, 'C4190'),
    'R4k53': ('4k53',  RES, '0603WAF4531T5E', UR, 'C25971'),
    'R5k1':  ('5k1',   RES, '0603WAF5101T5E', UR, 'C23186'),
    'R8k06': ('8k06',  RES, '0603WAF8061T5E', UR, 'C23112'),
    'R9k76': ('9k76',  RES, '0603WAF9761T5E', UR, 'C23128'),
    'R10k':  ('10k',   RES, '0603WAF1002T5E', UR, 'C25804'),
    'R16k9': ('16k9',  RES, '0603WAF1692T5E', UR, 'C25954'),
    'R22k':  ('22k',   RES, '0603WAF2202T5E', UR, 'C31850'),
    'R49k9': ('49k9',  RES, '0603WAF4992T5E', UR, 'C23184'),
    'R100k': ('100k',  RES, '0603WAF1003T5E', UR, 'C25803'),
    'R120k': ('120k',  RES, '0603WAF1203T5E', UR, 'C25808'),
    'R475k': ('475k',  RES1206, '1206W4F4753T5E', UR, 'C74155'),
    'RN220': ('4x220R', 'Resistor_SMD:R_Array_Convex_4x0603', '4D03WGJ0221T5E', UR, 'C29719'),
    'RN100k': ('4x100k', 'Resistor_SMD:R_Array_Convex_4x0603', '4D03WGJ0104T5E', UR, 'C1996'),
    # ---- capacitors
    'C100n':  ('100nF', CAP, 'CC0603KRX7R9BB104', 'YAGEO', 'C14663'),
    'C100ns': ('100nF', CAP, 'CC0603KRX7R9BB104', 'YAGEO', 'C14663'),  # antes 0402 16V; 0603 50V X7R
    'C100nHV': ('100nF/100V', CAP0805, 'CL21B104KCFNNNE', SAM, 'C28233'),
    'C1u':    ('1uF',   CAP, 'CL10A105KB8NNNC', SAM, 'C15849'),
    'C2u2':   ('2.2uF', CAP, 'CL10A225KO8NNNC', SAM, 'C23630'),
    'C4u7s':  ('4.7uF', CAP, 'CL10A475KO8NNNC', SAM, 'C19666'),  # antes 0402 10V; 0603 16V X5R (mas C efectiva a 3,3 V)
    'C10u':   ('10uF',  CAP, 'CL10A106KP8NNNC', SAM, 'C19702'),
    'C3p3':   ('3.3pF', CAP, '0603CG3R3C500NT', 'FH (Guangdong Fenghua Advanced Tech)', 'C1660'),
    'C10p':   ('10pF',  CAP, 'CL10C100JB8NNNC', SAM, 'C1634'),
    'C10pHV': ('10pF/100V', CAP, 'CC0603JRNPO0BN100', 'YAGEO', 'C576799'),
    'C15p':   ('15pF',  CAP, 'CL10C150JB8NNNC', SAM, 'C1644'),
    'C22p':   ('22pF',  CAP, 'CL10C220JB8NNNC', SAM, 'C1653'),
    'C180p':  ('180pF', CAP, 'CL10C181JB8NNNC', SAM, 'C17096'),
    # ---- misc passives
    'FB':    ('600R@100MHz', 'Inductor_SMD:L_0603_1608Metric', 'GZ1608D601TF', 'Sunlord', 'C1002'),
    # entrada +5V: toda la corriente de la placa pasa por aca (2 A)
    'FB2A':  ('600R@100MHz', 'Inductor_SMD:L_0805_2012Metric', 'HCB2012KF-601T20', 'TAI-TECH', 'C304329'),
    'PTC':   ('0.75A', 'Fuse:Fuse_1206_3216Metric', 'SMD1206B075TF/16', 'Brightking', 'C269118'),
    'L3u3':  ('3.3uH', 'instrumento:L_Abracon_AOTA-B201610', 'AOTA-B201610S3R3-101-T', 'Abracon LLC', 'C42411119'),
    'LED':   ('rojo', 'LED_SMD:LED_0603_1608Metric', 'KT-0603R', 'Hubei KENTO Elec', 'C2286'),
    # oscilador activo CMOS 1.8-3.3 V, +-10 ppm / +-20 ppm (hoja YXC YSO110TR); reemplaza al cristal ABM8-272-T3
    'OSC':   ('12MHz', 'instrumento:Oscillator_SMD_YXC_YSO110TR_2.0x1.6mm', 'OT7EL89CJI-111YLC-12M', 'YXC Crystal Oscillators', 'C7425461'),
    'SW':    ('TS-1187A', 'instrumento:SW_Push_1P1T_XKB_TS-1187A', 'TS-1187A-B-A-B', 'XKB Connection', 'C318884'),
    'Q':     ('2N7002', 'Package_TO_SOT_SMD:SOT-23', '2N7002', 'Jiangsu Changjing Electronics Technology Co., Ltd.', 'C8545'),
    'BAV199': ('BAV199', 'Package_TO_SOT_SMD:SOT-23', 'BAV199', 'Jiangsu Changjing Electronics Technology Co., Ltd.', 'C68971'),
    # ---- connectors
    'DIP2':  ('DSHP-02-R', 'Button_Switch_SMD:SW_DIP_SPSTx02_Slide_KingTek_DSHP02TS_W7.62mm_P1.27mm', 'DSHP-02-R', 'USAKRO', 'C7428604'),  # 50 VDC
    'H2':    ('1x02', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', 'PZ254V-11-02P', 'XFCN', 'C492401'),
    'H3':    ('1x03', 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical', 'PZ254V-11-03P', 'XFCN', 'C2937625'),
    'H2x05': ('2x05', 'Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical', 'PZ254V-12-10P', 'XFCN', 'C492422'),
    'H1x04': ('1x04', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical', 'PZ254V-11-04P', 'XFCN', 'C2691448'),
    'H2x12': ('2x12', 'Connector_PinHeader_2.54mm:PinHeader_2x12_P2.54mm_Vertical', 'PZ254V-12-24P', 'XFCN', 'C492429'),
    'USBC':  ('TYPE-C-31-M-12', 'instrumento:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 'TYPE-C-31-M-12', 'Korean Hroparts Elec', 'C165948'),
    'BNC':   ('KH-BNC50-3511', 'instrumento:BNC_Kinghelm_KH-BNC50-3511_Horizontal', 'KH-BNC50-3511', 'Shenzhen Kinghelm Elec', 'C2837587'),
    'TP':    ('TP', 'TestPoint:TestPoint_Pad_D1.5mm', '', '', ''),
    # ---- ICs
    'RP2350B': ('RP2350B', 'instrumento:QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm', 'RP2350B', 'Raspberry Pi', 'C42415655'),
    'FLASH':  ('P25Q16H', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'P25Q16H-SSH-IR', 'PUYA', 'C559216'),
    'PSRAM':  ('APS6404L', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'APS6404L-3SQR-SN', 'AP Memory', 'C5333729'),
    'XL9535': ('XL9535', 'Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm', 'XL9535', 'XINLUDA', 'C561273'),
    'MCP4728': ('MCP4728', 'Package_SO:MSOP-10_3x3mm_P0.5mm', 'MCP4728-E/UN', 'Microchip Tech', 'C108207'),
    'LVC8T245': ('SN74LVC8T245', 'Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm', 'SN74LVC8T245PWR', 'Texas Instruments', 'C27643'),
    'TPD4E': ('TPD4E05U06', 'Package_SON:USON-10_2.5x1.0mm_P0.5mm', 'TPD4E05U06DQAR', 'TECH PUBLIC', 'C2827646'),
    'USBLC6': ('USBLC6-2SC6', 'Package_TO_SOT_SMD:SOT-23-6', 'USBLC6-2SC6', 'TECH PUBLIC', 'C2827654'),
    'AP2112': ('AP2112K-3.3', 'Package_TO_SOT_SMD:SOT-23-5', 'AP2112K-3.3TRG1', 'TECH PUBLIC', 'C23380830'),
    'LM2776': ('LM2776', 'Package_TO_SOT_SMD:SOT-23-6', 'LM2776DBVR', 'Texas Instruments', 'C69527'),
    'TLV758': ('TLV75801P', 'Package_TO_SOT_SMD:SOT-23-5', 'TLV75801PDBVR', 'Texas Instruments', 'C2877852'),
    'INA226': ('INA226', 'Package_SO:MSOP-10_3x3mm_P0.5mm', 'INA226AIDGSR', 'Texas Instruments', 'C49851'),
    'HC4051': ('CD74HC4051', 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm', 'CD74HC4051PWR', 'Texas Instruments', 'C352826'),
    'SW3157': ('SN74LVC1G3157', 'Package_TO_SOT_SMD:SOT-23-6', 'SN74LVC1G3157DBVR', 'Texas Instruments', 'C10426'),
    'CMP':   ('AiP3202', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'AiP3202SA8.TR', 'Wuxi I-core', 'C52722728'),
    'OPA_FE': ('AiP8072', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'AiP8072SA8.TR', 'Wuxi I-core', 'C52953053'),
    'OPA_GEN': ('LMH6643', 'Package_SO:VSSOP-8_3x3mm_P0.65mm', 'LMH6643MMX/NOPB', 'Texas Instruments', 'C478382'),
    'OPA_LS': ('RS8752', 'Package_SO:MSOP-8_3x3mm_P0.65mm', 'RS8752XM', 'RUNIC', 'C255421'),
    'ADC':   ('MS9280', 'Package_SO:SSOP-28_5.3x10.2mm_P0.65mm', 'MS9280', 'Hangzhou Ruimeng Tech', 'C1509021'),
    'DAC':   ('MS9708', 'Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm', 'MS9708', 'Hangzhou Ruimeng Tech', 'C1509022'),
}
