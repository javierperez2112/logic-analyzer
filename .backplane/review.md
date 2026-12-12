# Design review

ok · scope save · 0 must change, 1 should, 50 notes

## Should

- **The project's DRC rules have older fab limits** (fab: boards/instrumento/instrumento.kicad_dru) The fab's profile, the board's options or its net classes changed since the section was written. Fix: Call fab_profile with action "drc" (the Fab panel's Write): it writes the fab's section and keeps every rule of the project's own.

## Notes

- **No Gerber and drill files in mfg/ yet** (outputs) A buy thread exports them when it orders; nothing to check before. Fix: Export Gerbers and drill files into mfg/<date>/ (kicad-cli pcb export gerbers / drill).
- **C102, C111, C202, C211 (CC0603JRNPO0BN100) is an extended part of the fab's stock** (bom: C102, C111, C202, C211) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **C103, C203 (CL10C181JB8NNNC) is an extended part of the fab's stock** (bom: C103, C203) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **C707, C708 (0603CG3R3C500NT) is an extended part of the fab's stock** (bom: C707, C708) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **D101, D201, D701 (BAV199) is an extended part of the fab's stock** (bom: D101, D201, D701) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **F401 (SMD1206B075TF/16) is an extended part of the fab's stock** (bom: F401) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **FB401 (HCB2012KF-601T20) is an extended part of the fab's stock** (bom: FB401) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J101, J201 (KH-BNC50-3511) is an extended part of the fab's stock** (bom: J101, J201) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J301 (TYPE-C-31-M-12) is an extended part of the fab's stock** (bom: J301) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J302 (PZ254V-11-03P) is an extended part of the fab's stock** (bom: J302) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J501 (PZ254V-12-10P) is an extended part of the fab's stock** (bom: J501) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J502 (PZ254V-12-10P) is an extended part of the fab's stock** (bom: J502) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J503 (PZ254V-11-04P) is an extended part of the fab's stock** (bom: J503) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J701 (KH-BNC50-3511) is an extended part of the fab's stock** (bom: J701) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J702 (PZ254V-11-03P) is an extended part of the fab's stock** (bom: J702) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **JP501 (PZ254V-11-03P) is an extended part of the fab's stock** (bom: JP501) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **L301 (AOTA-B201610S3R3-101-T) is an extended part of the fab's stock** (bom: L301) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R101, R102, R113, R114, R201, R202, R213, R214 (1206W4F4753T5E) is an extended part of the fab's stock** (bom: R101, R102, R113, R114) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R104, R204 (0603WAF4990T5E) is an extended part of the fab's stock** (bom: R104, R204) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R105, R205 (0603WAF2490T5E) is an extended part of the fab's stock** (bom: R105, R205) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R403 (WW08WR200FTL) is an extended part of the fab's stock** (bom: R403) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R405 (0603WAF9761T5E) is an extended part of the fab's stock** (bom: R405) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R406 (0603WAF1692T5E) is an extended part of the fab's stock** (bom: R406) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R408 (0603WAF8061T5E) is an extended part of the fab's stock** (bom: R408) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R704 (0603WAF1911T5E) is an extended part of the fab's stock** (bom: R704) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R706, R708 (0603WAF4531T5E) is an extended part of the fab's stock** (bom: R706, R708) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R709 (FRC2010F49R9TS) is an extended part of the fab's stock** (bom: R709) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **RN501, RN503, RN504, RN506, RN507, RN509, RN510, RN512 (4D03WGJ0221T5E) is an extended part of the fab's stock** (bom: RN501, RN503, RN504, RN506) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **RN502, RN505, RN508, RN511 (4D03WGJ0104T5E) is an extended part of the fab's stock** (bom: RN502, RN505, RN508, RN511) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **SW101, SW201 (DSHP-02-R) is an extended part of the fab's stock** (bom: SW101, SW201) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U101, U201 (AiP8072SA8.TR) is an extended part of the fab's stock** (bom: U101, U201) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U102, U202 (RS8752XM) is an extended part of the fab's stock** (bom: U102, U202) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U103, U203 (CD74HC4051PWR) is an extended part of the fab's stock** (bom: U103, U203) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U301 (RP2350B) is an extended part of the fab's stock** (bom: U301) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U302 (USBLC6-2SC6) is an extended part of the fab's stock** (bom: U302) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U303 (P25Q16H-SSH-IR) is an extended part of the fab's stock** (bom: U303) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U305 (XL9535) is an extended part of the fab's stock** (bom: U305) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U401, U402 (AP2112K-3.3TRG1) is an extended part of the fab's stock** (bom: U401, U402) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U403 (LM2776DBVR) is an extended part of the fab's stock** (bom: U403) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U404 (TLV75801PDBVR) is an extended part of the fab's stock** (bom: U404) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U405 (INA226AIDGSR) is an extended part of the fab's stock** (bom: U405) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U501, U502, U503, U504, U505 (TPD4E05U06DQAR) is an extended part of the fab's stock** (bom: U501, U502, U503, U504) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U506, U507 (SN74LVC8T245PWR) is an extended part of the fab's stock** (bom: U506, U507) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U601, U602 (MS9280) is an extended part of the fab's stock** (bom: U601, U602) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U603 (SN74LVC1G3157DBVR) is an extended part of the fab's stock** (bom: U603) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U604 (AiP3202SA8.TR) is an extended part of the fab's stock** (bom: U604) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U605 (MCP4728-E/UN) is an extended part of the fab's stock** (bom: U605) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U701 (MS9708) is an extended part of the fab's stock** (bom: U701) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U702 (LMH6643MMX/NOPB) is an extended part of the fab's stock** (bom: U702) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Y301 (OT7EL89CJI-111YLC-12M) is an extended part of the fab's stock** (bom: Y301) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## Not checked

- Fab options and board size: the board has no fab file (<name>.fab.json) to check
- DRC and ERC: run beside the design (the Checks panel); a full review waits for them fresh
- Agent-judged checks (datasheets against footprints): on demand and before an order
