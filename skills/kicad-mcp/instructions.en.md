# KiCad Project I/O

**[English](instructions.en.md)** | [简体中文](SKILL.md) · [Setup](../../docs/setup.en.md)

Read, edit and reopen KiCad projects. Follow the user's chosen language or infer it from their task. If unspecified and ambiguous, use `PCB_SKILL_LANG` then the Windows display language. Keep filenames, net names, units, numerical limits and original evidence intact.

Resolve directory junctions before finding the toolkit root above `skills`. If `.pcb/runtime.json` exists, run its `pcb.cmd` with `doctor`, `python`, `node`, `cli`, `route` or `sim` as appropriate. Preserve the working directory and use absolute paths. Run tools yourself and report any unavailable checks. Use the [script index](../pcb-design-workflow/scripts/README.md) for exact commands. Apply the [shared constraints](../pcb-design-workflow/references/constraints-zh.md) and [acceptance checks](../pcb-design-workflow/references/acceptance-zh.md) to the relevant scope. These detailed technical references are in Chinese. Explain their application in the user's language.

## Select and verify the editing method

Check the active project, sheet, board, library tables, unsaved edits and other writers. Run `pcb.cmd doctor --review` after setup changes. In a manual environment verify `KICAD_CLI`, `KICAD_PYTHON` with pcbnew, and the MCP server. Consult the [script index](../pcb-design-workflow/scripts/README.md) for tool capabilities.

1. Use the native CLI for checks and exports. Choose MCP for supported interactive changes or KiCad Python for controlled offline edits on a copy. Use trusted, explicitly configured endpoints only. Keep loopback bridges local and stop them when done.
2. Keep one writer. Resolve unsaved edits before saving a batch. Retain the generator, actual call file and baseline. Check input revision, process exit status and output timestamps. On a failed write, stop that batch and check disk state before retrying. Avoid overwriting changes from a stale GUI.
3. Resolve multi-unit symbols per unit, including hidden power pins. Use actual hierarchical net names. Check whether coordinates are page-relative or measured in millimeters right and down from the board's upper left. Validate origin, rotation, bottom mirroring and nonrectangular outlines on known features.
4. Preserve file format, library tables, hierarchy and stable unique IDs. Reopen the saved files using native tools and compare components, assembly fields, pad nets, layer stack, filled zones and both sides. Read back generated previews and the affected endpoints. Keep write failures and skipped checks visible.
5. Before routing or simulations, verify the chosen executable, library and tool versions. Keep solver-specific DLL paths and Python packages scoped to subprocesses. Use the managed router pair and dedicated openEMS environment where applicable.

## Simulation and evidence

When requested or needed to resolve a design risk, verify the revision, actual models, stack, operating conditions, probes and limits. Run supported cases independently. Use `pcb.cmd sim --config FILE --lang en` for English or `--lang zh` for Chinese. Use the same stimuli, endpoints and limits to compare revisions.

- [Circuit and thermal inputs](../pcb-design-workflow/references/simulation-zh.md) cover `electrothermal`, `transient` and `si`. Check model ranges, waveform sampling, parasitics and channel assumptions.
- [3D inputs](../pcb-design-workflow/references/3d-zh.md) cover `cfd3d`, `junction` and `em3d`. Distinguish board, case and junction temperature. Without reliable ports, deliver geometry only.
- [Enclosure and emissions](../pcb-design-workflow/references/enclosure-emc-zh.md) cover `enclosure`, `natural`, `sparams`, `emc` and `conducted`. Separate fan and passive cases. Check geometry, ports and receiver network.
- [Immunity](../pcb-design-workflow/references/immunity-zh.md) covers `rs`, `cs`, `esd`, `eft` and `surge`. Verify polarity, coupling paths, protection stress and test duration. Separate electrical limits from functional performance.

Deliver the report paths, assumptions, numerical margins, warnings and incomplete checks. Explain what requires hardware testing. Never use demonstration values as project data or infer certification from solver completion.
