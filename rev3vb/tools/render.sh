#!/bin/sh
# Board renders: top (front copper + silk) and back.
set -e
cd "$(dirname "$0")/.."
mkdir -p build docs
kicad-cli pcb export svg -o build/top.svg --layers F.Cu,F.SilkS,F.Mask,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet atx-opto.kicad_pcb >/dev/null
kicad-cli pcb export svg -o build/back.svg --layers B.Cu,B.SilkS,Edge.Cuts --mirror --page-size-mode 2 --exclude-drawing-sheet atx-opto.kicad_pcb >/dev/null
kicad-cli pcb export svg -o build/fab.svg --layers F.Fab,F.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet atx-opto.kicad_pcb >/dev/null
rsvg-convert -w 1800 -b '#0b3d1e' build/top.svg -o docs/rev3vb-top.png
rsvg-convert -w 1800 -b '#0b3d1e' build/back.svg -o docs/rev3vb-back.png
rsvg-convert -w 1800 -b white build/fab.svg -o docs/rev3vb-assembly.png
kicad-cli pcb export svg -o build/labeled.svg --layers F.Cu,F.SilkS,F.Fab,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet atx-opto.kicad_pcb >/dev/null
rsvg-convert -w 2000 -b '#0b3d1e' build/labeled.svg -o docs/rev3vb-top-labeled.png
