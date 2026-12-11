# Design review

ok · scope save · 0 must change, 1 should, 1 notes

## Should

- **The fab's limits are not in the project's DRC rules** (fab: boards/instrumento/instrumento.kicad_dru) DRC does not check the board against the fab: tracks, holes, rings and clearances the fab cannot make pass unseen. Fix: Call fab_profile with action "drc" (the Fab panel's Write): it writes the fab's section and keeps every rule of the project's own.

## Notes

- **No Gerber and drill files in mfg/ yet** (outputs) A buy thread exports them when it orders; nothing to check before. Fix: Export Gerbers and drill files into mfg/<date>/ (kicad-cli pcb export gerbers / drill).

## Not checked

- Fab options and board size: the board has no fab file (<name>.fab.json) to check
- BOM stock: lookup pending for U601, U602; U603; U604; U605
- DRC and ERC: run beside the design (the Checks panel); a full review waits for them fresh
- Agent-judged checks (datasheets against footprints): on demand and before an order
