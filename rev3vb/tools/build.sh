#!/bin/sh
# Regenerate schematic, board, checks and fab outputs.  Needs KiCad 7+ (kicad-cli, pcbnew python).
set -e
cd "$(dirname "$0")/.."
mkdir -p build fab docs
python3 tools/gen_sch.py
kicad-cli sch export netlist --format kicadsexpr -o build/sch.net atx-opto.kicad_sch >/dev/null
python3 tools/netcheck.py build/sch.net
python3 tools/gen_pcb.py
python3 tools/drc.py atx-opto.kicad_pcb docs/drc-report.txt
grep Found docs/drc-report.txt
kicad-cli pcb export gerbers -o fab/ --subtract-soldermask \
  --layers F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,F.Paste,Edge.Cuts atx-opto.kicad_pcb >/dev/null
kicad-cli pcb export drill -o fab/ --format excellon --drill-origin absolute \
  --excellon-zeros-format decimal --excellon-units mm --excellon-separate-th \
  --generate-map --map-format pdf atx-opto.kicad_pcb >/dev/null
kicad-cli pcb export pos -o fab/atx-opto-top-pos.csv --side front --format csv --units mm --smd-only --use-drill-file-origin atx-opto.kicad_pcb >/dev/null
python3 tools/assembly.py
kicad-cli sch export pdf -o docs/atx-opto-schematic.pdf atx-opto.kicad_sch >/dev/null
./tools/render.sh
