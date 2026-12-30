# Fabrication Export

**[English](instructions.en.md)** | [简体中文](SKILL.md) · [Setup](../../docs/setup.en.md)

Verify Gerbers, drills, BOM and placement files. Follow the user's chosen language or infer it from their task. If unspecified and ambiguous, use `PCB_SKILL_LANG` then the Windows display language. Keep filenames, net names, units, numerical limits and original evidence intact.

Resolve directory junctions before finding the toolkit root above `skills`. If `.pcb/runtime.json` exists, run its `pcb.cmd` with `doctor`, `python`, `node`, `cli`, `route` or `sim` as appropriate. Preserve the working directory and use absolute paths. Run tools yourself and report any unavailable checks. Use the [script index](../pcb-design-workflow/scripts/README.md) for exact commands. Apply the [shared constraints](../pcb-design-workflow/references/constraints-zh.md) and [acceptance checks](../pcb-design-workflow/references/acceptance-zh.md) to the relevant scope. These detailed technical references are in Chinese. Explain their application in the user's language.

## Confirm the release candidate

Match project revision, variant and fabricator process with the actual order. Verify layer order, dielectrics, thickness, finished copper, finish, mask, controlled impedance and tolerances. Recalculate current and impedance after stack changes. Check track and clearance minima, edge distances, annular rings, slots, routing, scoring and panel requirements.

Distinguish PTH, NPTH, blind and buried vias, backdrill, filling, capping and tenting. Confirm solder mask webs, stencil apertures for exposed pads, tooling, fiducials, fixture and test probe access. Verify filled copper, ERC, DRC, warnings, exceptions, unconnected items and schematic consistency. Repeat affected checks after an origin, stack or rule change.

## Generate and read back

Use KiCad Python with `export_fab.py --project P` on a full project copy and a fresh output directory. It writes under `fab`. Use `--set-origin` only for an authorized auxiliary origin change because it edits the board. Confirm layer data before any `set_stackup.mjs` update.

Reopen all Gerbers and drills. Check outline closure, units, orientation, layer count and order, copper polarity, drill registration, mask, paste, silkscreen and variant markings. Match references, quantities, DNP, orientation, side, origin and rotations across BOM, placement and assembly drawings. Inspect mirrored bottom components and polarized parts explicitly.

Separate fabrication and assembly outputs. Include a manifest of revision, sources, tool versions, checks, vendor assumptions, approved exceptions and unresolved risks. Keep stale and temporary files out of the package. Flag blocking issues before release. Do not order boards or transmit production data unless requested.

## Simulation and evidence

When requested or needed to resolve a design risk, verify the revision, actual models, stack, operating conditions, probes and limits. Run supported cases independently. Use `pcb.cmd sim --config FILE --lang en` for English or `--lang zh` for Chinese. Use the same stimuli, endpoints and limits to compare revisions.

- [Circuit and thermal inputs](../pcb-design-workflow/references/simulation-zh.md) cover `electrothermal`, `transient` and `si`. Check model ranges, waveform sampling, parasitics and channel assumptions.
- [3D inputs](../pcb-design-workflow/references/3d-zh.md) cover `cfd3d`, `junction` and `em3d`. Distinguish board, case and junction temperature. Without reliable ports, deliver geometry only.
- [Enclosure and emissions](../pcb-design-workflow/references/enclosure-emc-zh.md) cover `enclosure`, `natural`, `sparams`, `emc` and `conducted`. Separate fan and passive cases. Check geometry, ports and receiver network.
- [Immunity](../pcb-design-workflow/references/immunity-zh.md) covers `rs`, `cs`, `esd`, `eft` and `surge`. Verify polarity, coupling paths, protection stress and test duration. Separate electrical limits from functional performance.

Deliver the report paths, assumptions, numerical margins, warnings and incomplete checks. Explain what requires hardware testing. Never use demonstration values as project data or infer certification from solver completion.
