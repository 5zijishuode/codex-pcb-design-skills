# PCB Placement

**[English](instructions.en.md)** | [简体中文](SKILL.md) · [Setup](../../docs/setup.en.md)

Place parts for return paths, cooling and assembly. Follow the user's chosen language or infer it from their task. If unspecified and ambiguous, use `PCB_SKILL_LANG` then the Windows display language. Keep filenames, net names, units, numerical limits and original evidence intact.

Resolve directory junctions before finding the toolkit root above `skills`. If `.pcb/runtime.json` exists, run its `pcb.cmd` with `doctor`, `python`, `node`, `cli`, `route` or `sim` as appropriate. Preserve the working directory and use absolute paths. Run tools yourself and report any unavailable checks. Use the [script index](../pcb-design-workflow/scripts/README.md) for exact commands. Apply the [shared constraints](../pcb-design-workflow/references/constraints-zh.md) and [acceptance checks](../pcb-design-workflow/references/acceptance-zh.md) to the relevant scope. These detailed technical references are in Chinese. Explain their application in the user's language.

## Place from fixed geometry to electrical loops

1. Check outline, datum, cutouts, height zones, mounting hardware and connector mating direction. Lock approved connectors, switches, LEDs and mounting holes. Include cable bend space, insertion paths, underside protrusions, tooling and enclosure clearances. Record uncertain dimensions.
2. Group parts by function, current flow and noise sensitivity. Keep input filtering and protection near entry, bypass capacitors at supply pins with short returns, and switching loops compact. Keep feedback, clocks, references, RF and sensor inputs away from high dv/dt regions. Preserve isolation and antenna keepouts.
3. Plan breakout, ground continuity, nearby return vias and distribution for each layer before committing positions. Reserve copper width, via banks and thermal paths. Check access to test points, rework, polarity, pin 1, reference designators and assembly direction. Align groups only where electrical and mechanical requirements allow.
4. Use `place.py --project P --dump placement.json` to capture a baseline and `fp_sizes.py` to check footprints. Save the placement generator and mark product front. Coordinates are millimeters from the outline's upper left. Preview `place.py --project P placement.json` for overlap, omissions and bounds. Apply to a copy with `--apply` or create an MCP batch with `--mcp` only after review.
5. Inspect both sides and actual 3D envelopes after saving. Check route escape, return paths, thermal spreading and interface access. Move parts when a major detour or missing plane indicates a placement problem. Give routing a list of locks, reserved corridors and critical loops.

## Simulation and evidence

When requested or needed to resolve a design risk, verify the revision, actual models, stack, operating conditions, probes and limits. Run supported cases independently. Use `pcb.cmd sim --config FILE --lang en` for English or `--lang zh` for Chinese. Use the same stimuli, endpoints and limits to compare revisions.

- [Circuit and thermal inputs](../pcb-design-workflow/references/simulation-zh.md) cover `electrothermal`, `transient` and `si`. Check model ranges, waveform sampling, parasitics and channel assumptions.
- [3D inputs](../pcb-design-workflow/references/3d-zh.md) cover `cfd3d`, `junction` and `em3d`. Distinguish board, case and junction temperature. Without reliable ports, deliver geometry only.
- [Enclosure and emissions](../pcb-design-workflow/references/enclosure-emc-zh.md) cover `enclosure`, `natural`, `sparams`, `emc` and `conducted`. Separate fan and passive cases. Check geometry, ports and receiver network.
- [Immunity](../pcb-design-workflow/references/immunity-zh.md) covers `rs`, `cs`, `esd`, `eft` and `surge`. Verify polarity, coupling paths, protection stress and test duration. Separate electrical limits from functional performance.

Deliver the report paths, assumptions, numerical margins, warnings and incomplete checks. Explain what requires hardware testing. Never use demonstration values as project data or infer certification from solver completion.
