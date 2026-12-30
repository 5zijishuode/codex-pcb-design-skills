# Schematic Design

**[English](instructions.en.md)** | [简体中文](SKILL.md) · [Setup](../../docs/setup.en.md)

Select parts and check KiCad schematics pin by pin. Follow the user's chosen language or infer it from their task. If unspecified and ambiguous, use `PCB_SKILL_LANG` then the Windows display language. Keep filenames, net names, units, numerical limits and original evidence intact.

Resolve directory junctions before finding the toolkit root above `skills`. If `.pcb/runtime.json` exists, run its `pcb.cmd` with `doctor`, `python`, `node`, `cli`, `route` or `sim` as appropriate. Preserve the working directory and use absolute paths. Run tools yourself and report any unavailable checks. Use the [script index](../pcb-design-workflow/scripts/README.md) for exact commands. Apply the [shared constraints](../pcb-design-workflow/references/constraints-zh.md) and [acceptance checks](../pcb-design-workflow/references/acceptance-zh.md) to the relevant scope. These detailed technical references are in Chinese. Explain their application in the user's language.

## Turn requirements into a circuit

1. Identify input range, current, timing, interface levels, startup sequence, protection, environmental limits, variants and unavailable specifications. Trace each function through the power tree. Select exact part numbers and package variants from applicable datasheets. Verify voltage, power, thermal and tolerance margins at the operating extremes.
2. Check every symbol unit, physical pad number, exposed pad and hidden supply pin against the package drawing. Verify footprint dimensions, connector mating view and pin 1. Document deliberate no-connects. Check enable, reset, boot straps, pulls, bypass capacitors, feedback, terminations, programming access, fault currents and protection polarity.
3. Group sheets by signal flow. Use real hierarchy, consistent power symbols and labels, unambiguous junctions and legible values. Avoid dangling wires, labels covering pins and misleading crossings. Keep library dependencies reproducible. Capture manufacturer identifiers and DNP variants in component fields.
4. Generate and reopen a project copy. Run ERC on all sheets, check the netlist independently with `verify_netlist.mjs` where applicable and compare expected endpoints with pads. Resolve warnings at their cause. Retain project-specific exceptions and reasons. Render each sheet for visual review.
5. For placement and routing, list rail sources, load and return pads, simultaneous and startup loads, voltage-drop allocation across devices and copper, and allowed autorouter nets. Split nets at fuses, shunts, converters, beads and connectors. Reserve constrained handling for clocks, differential pairs, RF, sensing, isolation, supply and feedback. Supply validated circuit models for simulations.

## Simulation and evidence

When requested or needed to resolve a design risk, verify the revision, actual models, stack, operating conditions, probes and limits. Run supported cases independently. Use `pcb.cmd sim --config FILE --lang en` for English or `--lang zh` for Chinese. Use the same stimuli, endpoints and limits to compare revisions.

- [Circuit and thermal inputs](../pcb-design-workflow/references/simulation-zh.md) cover `electrothermal`, `transient` and `si`. Check model ranges, waveform sampling, parasitics and channel assumptions.
- [3D inputs](../pcb-design-workflow/references/3d-zh.md) cover `cfd3d`, `junction` and `em3d`. Distinguish board, case and junction temperature. Without reliable ports, deliver geometry only.
- [Enclosure and emissions](../pcb-design-workflow/references/enclosure-emc-zh.md) cover `enclosure`, `natural`, `sparams`, `emc` and `conducted`. Separate fan and passive cases. Check geometry, ports and receiver network.
- [Immunity](../pcb-design-workflow/references/immunity-zh.md) covers `rs`, `cs`, `esd`, `eft` and `surge`. Verify polarity, coupling paths, protection stress and test duration. Separate electrical limits from functional performance.

Deliver the report paths, assumptions, numerical margins, warnings and incomplete checks. Explain what requires hardware testing. Never use demonstration values as project data or infer certification from solver completion.
