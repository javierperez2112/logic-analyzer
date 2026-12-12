"""Write a copy of the board project that stable KiCad 10.0 can open.

The design is kept in Backplane's KiCad 10.99, whose file format KiCad 10.0
cannot read. This rewrites the few things that differ into extra/kicad10/.
The files in boards/instrumento/ are only read. The copy is overwritten on every
run, so do not keep edits in it.

Run: python extra/scripts/export_kicad10.py
"""
import math
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "boards" / "instrumento"
DST_NAME = "instrumento"
DST = ROOT / "extra" / "kicad10" / "instrumento"

SCH_VERSION = "20260306"  # newest format KiCad 10.0 writes
PCB_VERSION = "20260206"

COPY_FILES = ["instrumento.kicad_pro", "instrumento.kicad_dru", "instrumento.kicad_sym", "fp-lib-table", "sym-lib-table"]
COPY_DIRS = ["instrumento.pretty", "instrumento.3dshapes"]


def set_version(text, version):
    text, count = re.subn(r"\(version \d{8}\)", f"(version {version})", text, count=1)
    if count != 1:
        raise SystemExit("file has no version line")
    return text


def placement(match):
    """10.99 footprint (transform ...) block -> 10.0 (at x y angle)."""
    indent, body = match.group(1), match.group(2)
    move = re.search(r"\(translate (\S+) (\S+?)\)", body)
    turn = re.search(r"\(rotate (\S+?)\)", body)
    scale = re.search(r"\(scale (\S+) (\S+?)\)", body)
    if not move or (scale and scale.groups() != ("1", "1")):
        raise SystemExit("a footprint placement KiCad 10.0 cannot express:" + body)
    angle = f" {turn.group(1)}" if turn else ""
    return f"{indent}(at {move.group(1)} {move.group(2)}{angle})\n"


def footprint_zones(match):
    """10.99 keeps a footprint's zones relative to it, 10.0 in board coordinates."""
    body = match.group(0)
    if "\n\t\t(zone\n" not in body:
        return body
    x0, y0 = map(float, re.search(r"\(translate (\S+) (\S+?)\)", body).groups())
    turn = re.search(r"\(rotate (\S+?)\)", body)
    a = math.radians(float(turn.group(1)) if turn else 0.0)

    def point(m):
        x, y = float(m.group(1)), float(m.group(2))
        bx = x0 + x * math.cos(a) + y * math.sin(a)
        by = y0 - x * math.sin(a) + y * math.cos(a)
        return f"(xy {round(bx, 6):g} {round(by, 6):g})"

    return re.sub(r"^\t\t\(zone\n.*?^\t\t\)\n",
                  lambda z: re.sub(r"\(xy (\S+) (\S+?)\)", point, z.group(0)),
                  body, flags=re.M | re.S)


def dedupe_properties(match):
    """10.99 repeats user fields (MPN, Manufacturer...) on footprints; keep one per name (the first with text)."""
    body = match.group(0)
    props = list(re.finditer(r'^\t\t\(property "([^"]*)" "([^"]*)"\n.*?^\t\t\)\n', body, flags=re.M | re.S))
    keep, drop = {}, []
    for m in props:
        name, text = m.group(1), m.group(2)
        if name not in keep:
            keep[name] = m
        elif not keep[name].group(2) and text:
            drop.append(keep[name]); keep[name] = m
        else:
            drop.append(m)
    for m in sorted(drop, key=lambda m: -m.start()):
        body = body[:m.start()] + body[m.end():]
    return body



def convert_board(text):
    text = set_version(text, PCB_VERSION)
    text = re.sub(r"^\t\(footprint .*?^\t\)\n", dedupe_properties, text, flags=re.M | re.S)
    text = re.sub(r"^\t\(footprint .*?^\t\)\n", footprint_zones, text, flags=re.M | re.S)
    text = re.sub(r"^(\t+)\(transform\n(.*?)^\1\)\n", placement, text, flags=re.M | re.S)
    # stackup and plot settings that 10.0 does not know
    return re.sub(r"^\t+\((?:spec_frequency|dielectric_model|pngdpi|pngantialias) [^()]*\)\n",
                  "", text, flags=re.M)


def write(name, text):
    (DST / name).write_text(text, encoding="utf-8", newline="\n")


def main():
    DST.mkdir(parents=True, exist_ok=True)
    for name in COPY_FILES:
        shutil.copy2(SRC / name, DST / name)
    for name in COPY_DIRS:
        # start clean, so footprints the design no longer has do not linger
        shutil.rmtree(DST / name, ignore_errors=True)
        shutil.copytree(SRC / name, DST / name)
    for sch in sorted(SRC.glob("*.kicad_sch")):
        write(sch.name, set_version(sch.read_text(encoding="utf-8"), SCH_VERSION))
    write("instrumento.kicad_pcb",
          convert_board((SRC / "instrumento.kicad_pcb").read_text(encoding="utf-8")))
    print(DST)


if __name__ == "__main__":
    main()
