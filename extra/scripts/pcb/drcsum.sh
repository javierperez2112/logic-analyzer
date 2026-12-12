#!/bin/bash
# resumen de DRC del tablero guardado (sin recomponer zonas): drcsum.sh [todo]
KC="C:/Users/jbplo/AppData/Local/Backplane/kicad/10.99.0-bp.13.5/bin/kicad-cli.exe"
PY=/c/Users/jbplo/AppData/Local/Temp/kipyenv/Scripts/python.exe
cd /d/Desktop/backplane-test/logic-analyzer
"$KC" pcb drc --severity-all --format json -o /tmp/xt/drc.json boards/instrumento/instrumento.kicad_pcb >/dev/null 2>&1
$PY - "$1" <<'PYEOF'
import json,sys,collections
d=json.load(open('C:/Users/jbplo/AppData/Local/Temp/xt/drc.json'))
c=collections.Counter(v['type'] for v in d['violations']); print(dict(c)); print('unconnected',len(d['unconnected_items']))
skip=('silk_overlap','silk_over_copper','text_height','text_thickness','lib_footprint_mismatch','silk_edge_clearance','copper_edge_clearance') if sys.argv[1:]!=['todo'] else ()
for v in d['violations']:
    if v['type'] not in skip:
        print(v['type'],'|',' || '.join(i['description'][:60] for i in v['items']),'@',[(round(i['pos']['x'],1),round(i['pos']['y'],1)) for i in v['items']][:1])
PYEOF
