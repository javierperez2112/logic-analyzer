#!/bin/sh
# Rehace la serigrafia: rotulos (apply_silk, silk_la), referencias (place_refs), quita campos duplicados y guarda.  silk_all.sh <sock>
KP=/c/Users/jbplo/AppData/Local/Temp/kipyenv/Scripts/python.exe; S="$1"; B=D:/Desktop/backplane-test/logic-analyzer/boards/instrumento/instrumento.kicad_pcb
D=C:/Users/jbplo/AppData/Local/Temp/inst_pcb
$KP ginfo.py "$S" | tail -1; $KP apply_silk.py "$S" | tail -1; $KP silk_la.py "$S" | tail -1; $KP place_refs.py "$S" 2>&1 | tail -2 | cut -c1-90
$KP save.py "$S" | tail -1; $KP $D/dupf.py $B $D/dups.json | tail -1; $KP del_ids.py "$S" $D/dups.json | tail -1; $KP save.py "$S" | tail -1
