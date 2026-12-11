# Design review

ok · scope save · 0 must change, 1 should, 5 notes

## Should

- **The project's DRC rules have older fab limits** (fab: boards/instrumento/instrumento.kicad_dru) The fab's profile, the board's options or its net classes changed since the section was written. Fix: Call fab_profile with action "drc" (the Fab panel's Write): it writes the fab's section and keeps every rule of the project's own.

## Notes

- **No Gerber and drill files in mfg/ yet** (outputs) A buy thread exports them when it orders; nothing to check before. Fix: Export Gerbers and drill files into mfg/<date>/ (kicad-cli pcb export gerbers / drill).
- **U601, U602 (MS9280) is an extended part of the fab's stock** (bom: U601, U602) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U603 (SN74LVC1G3157DBVR) is an extended part of the fab's stock** (bom: U603) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U604 (AiP3202SA8.TR) is an extended part of the fab's stock** (bom: U604) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U605 (MCP4728-E/UN) is an extended part of the fab's stock** (bom: U605) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## Not checked

- Fab options and board size: the board has no fab file (<name>.fab.json) to check
- DRC and ERC: run beside the design (the Checks panel); a full review waits for them fresh
- Agent-judged checks (datasheets against footprints): on demand and before an order
