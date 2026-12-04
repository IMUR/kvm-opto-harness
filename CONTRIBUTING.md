# Contributing

This is a small hardware project published so people can use it and pick holes in it. All of these are welcome as GitHub issues:

- **Critique.** "This will not work because..." is the most valuable kind. Point at the schematic, a footprint, a clearance, an assumption in `docs/design-notes.md`.
- **Build reports.** Which revision, which KVM (ESP-KVM, PiKVM, other), which motherboard, what worked, what did not. Photos help.
- **Measurements.** PLED voltage and current on your motherboard, with and without the case LED connected.
- **Fixes.** Pull requests are fine. For board changes, either edit the generator scripts in `tools/` and run `tools/build.sh`, or edit the KiCad files by hand and say so in the PR, so the scripts can be brought back in line.

Please say which revision you are talking about. J2 pin numbering differs between rev 1 and rev 2.
