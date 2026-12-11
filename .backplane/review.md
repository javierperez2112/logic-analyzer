# Design review

ok · scope save · 0 must change, 1 should, 12 notes

## Should

- **The project's DRC rules have older fab limits** (fab: boards/instrumento/instrumento.kicad_dru) The fab's profile, the board's options or its net classes changed since the section was written. Fix: Call fab_profile with action "drc" (the Fab panel's Write): it writes the fab's section and keeps every rule of the project's own.

## Notes

- **No Gerber and drill files in mfg/ yet** (outputs) A buy thread exports them when it orders; nothing to check before. Fix: Export Gerbers and drill files into mfg/<date>/ (kicad-cli pcb export gerbers / drill).
- **C102, C111 (CC0603JRNPO0BN100) is an extended part of the fab's stock** (bom: C102, C111) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **C103 (CL10C181JB8NNNC) is an extended part of the fab's stock** (bom: C103) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **D101 (BAV199) is an extended part of the fab's stock** (bom: D101) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J101 (KH-BNC50-3511) is an extended part of the fab's stock** (bom: J101) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R101, R102, R113, R114 (1206W4F4753T5E) is an extended part of the fab's stock** (bom: R101, R102, R113, R114) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R104 (0603WAF4990T5E) is an extended part of the fab's stock** (bom: R104) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **R105 (0603WAF2490T5E) is an extended part of the fab's stock** (bom: R105) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **SW101 (DSHP-02-R) is an extended part of the fab's stock** (bom: SW101) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U101 (AiP8072SA8.TR) is an extended part of the fab's stock** (bom: U101) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U102 (RS8752XM) is an extended part of the fab's stock** (bom: U102) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U103 (CD74HC4051PWR) is an extended part of the fab's stock** (bom: U103) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## Not checked

- Fab options and board size: the board has no fab file (<name>.fab.json) to check
- DRC and ERC: run beside the design (the Checks panel); a full review waits for them fresh
- Agent-judged checks (datasheets against footprints): on demand and before an order
