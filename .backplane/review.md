# Design review

ok · scope save · 0 must change, 1 should, 10 notes

## Should

- **The fab's limits are not in the project's DRC rules** (fab: boards/instrumento/instrumento.kicad_dru) DRC does not check the board against the fab: tracks, holes, rings and clearances the fab cannot make pass unseen. Fix: Call fab_profile with action "drc" (the Fab panel's Write): it writes the fab's section and keeps every rule of the project's own.

## Notes

- **Board setup minimum min_clearance is 0.0 mm, the fab's is 0.09 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-12-11. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **Board setup minimum min_text_height is 0.8 mm, the fab's is 1.0 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-12-11. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **Board setup minimum min_text_thickness is 0.08 mm, the fab's is 0.15 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-12-11. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **No Gerber and drill files in mfg/ yet** (outputs) A buy thread exports them when it orders; nothing to check before. Fix: Export Gerbers and drill files into mfg/<date>/ (kicad-cli pcb export gerbers / drill).
- **J501 (PZ254V-12-24P) is an extended part of the fab's stock** (bom: J501) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **JP501 (PZ254V-11-03P) is an extended part of the fab's stock** (bom: JP501) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **RN501, RN503, RN504, RN506, RN507, RN509, RN510, RN512 (4D03WGJ0221T5E) is an extended part of the fab's stock** (bom: RN501, RN503, RN504, RN506) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **RN502, RN505, RN508, RN511 (4D03WGJ0104T5E) is an extended part of the fab's stock** (bom: RN502, RN505, RN508, RN511) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U501, U502, U503, U504, U505 (TPD4E05U06DQAR) is an extended part of the fab's stock** (bom: U501, U502, U503, U504) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).
- **U506, U507 (SN74LVC8T245PWR) is an extended part of the fab's stock** (bom: U506, U507) The fab charges a loading fee per extended part. Fix: A basic or preferred equivalent saves the fee (pcbparts jlc_find_alternatives).

## Not checked

- Fab options and board size: the board has no fab file (<name>.fab.json) to check
- DRC and ERC: run beside the design (the Checks panel); a full review waits for them fresh
- Agent-judged checks (datasheets against footprints): on demand and before an order
