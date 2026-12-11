# Design review

ok · scope save · 0 must change, 1 should, 9 notes

## Should

- **The project's DRC rules have older fab limits** (fab: boards/instrumento/instrumento.kicad_dru) The fab's profile, the board's options or its net classes changed since the section was written. Fix: Call fab_profile with action "drc" (the Fab panel's Write): it writes the fab's section and keeps every rule of the project's own.

## Notes

- **No Gerber and drill files in mfg/ yet** (outputs) A buy thread exports them when it orders; nothing to check before. Fix: Export Gerbers and drill files into mfg/<date>/ (kicad-cli pcb export gerbers / drill).
- **J301 (TYPE-C-31-M-12) is an extended part of the fab's stock** (bom: J301) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **J302 (PZ254V-11-03P) is an extended part of the fab's stock** (bom: J302) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **L301 (AOTA-B201610S3R3-101-T) is an extended part of the fab's stock** (bom: L301) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U301 (RP2350B) is an extended part of the fab's stock** (bom: U301) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U302 (USBLC6-2SC6) is an extended part of the fab's stock** (bom: U302) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U303 (P25Q16H-SSH-IR) is an extended part of the fab's stock** (bom: U303) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U305 (XL9535) is an extended part of the fab's stock** (bom: U305) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **Y301 (ABM8-272-T3) is an extended part of the fab's stock** (bom: Y301) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## Not checked

- Fab options and board size: the board has no fab file (<name>.fab.json) to check
- DRC and ERC: run beside the design (the Checks panel); a full review waits for them fresh
- Agent-judged checks (datasheets against footprints): on demand and before an order
