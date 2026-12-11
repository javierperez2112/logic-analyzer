#!/bin/sh
# regenerate, ERC, netlist, render (pdf -> png per page)
set -e
PY=/c/Users/jbplo/AppData/Local/Python/bin/python.exe
CLI="$BACKPLANE_KICAD_CLI"
O=C:/Users/jbplo/AppData/Local/Temp/inst_out
D=/d/Desktop/backplane-test/logic-analyzer
cd $D/extra/scripts
$PY gen_instrumento.py
cd $D/boards/instrumento
"$CLI" sch erc --format json -o $O/erc.json instrumento.kicad_sch 2>&1 | grep -v Fontconfig | grep -v "^Saved" || true
"$CLI" sch export netlist --format kicadsexpr -o $O/inst.net instrumento.kicad_sch 2>&1 | grep -v Fontconfig || true
$PY -c "
import json
d=json.load(open('$O/erc.json',encoding='utf8'))
for s in d['sheets']:
  for v in s['violations']:
    print(v['severity'], s['path'],v['type'],v['description'])
    for it in v['items']: print('    ',it['description'],it['pos'])
"
if [ "$1" = "render" ]; then
  "$CLI" sch export pdf -o $O/inst.pdf instrumento.kicad_sch 2>&1 | grep -v Fontconfig || true
  rm -f $O/pg-*.png
  pdftoppm -r ${2:-80} -png $O/inst.pdf $O/pg
  rm -f $O/hi-*.png; pdftoppm -r 150 -png $O/inst.pdf $O/hi
fi
