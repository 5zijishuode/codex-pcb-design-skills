# PCB Design & Review

**[English](instructions.en.md)** | [简体中文](SKILL.md) · [Setup](../../docs/setup.en.md)

Design, revise, verify and simulate KiCad PCBs. Follow the user's chosen language or infer it from their task. If unspecified and ambiguous, use `PCB_SKILL_LANG` then the Windows display language. Keep filenames, net names, units, numerical limits and original evidence intact.

Resolve directory junctions before finding the toolkit root above `skills`. If `.pcb/runtime.json` exists, run its `pcb.cmd` with `doctor`, `python`, `node`, `cli`, `route` or `sim` as appropriate. Preserve the working directory and use absolute paths. Run tools yourself and report any unavailable checks. Use the [script index](scripts/README.md) for exact commands. Apply the [shared constraints](references/constraints-zh.md) and [acceptance checks](references/acceptance-zh.md) to the relevant scope. These detailed technical references are in Chinese. Explain their application in the user's language.

## Choose the task and establish the baseline

Identify the intended deliverable. Ask for the goal if only the skill name was supplied. For a review, inspect without editing. For a design or authorized revision, deliver the actual editable project and verify saved changes. For simulation alone, use the model workflow below. Keep independent work moving and group questions about missing design decisions.

Match the root project, schematic hierarchy, PCB, revision and assembly variant. Record source hashes and earlier findings. Preserve locked objects, outline, mounting holes, connectors, layer count and net definitions unless the request allows changes. Establish requirements from the order, component data, operating conditions and fabrication process. Treat examples as syntax only. See the [design review procedure](references/design-review-zh.md).

## Plan the board

1. Use `$pcb-schematic` to verify part choices, pins, startup behavior and net intent. Give `$pcb-placement` the enclosure, heat sources, current loops, return paths and critical interfaces. Use `$kicad-mcp` to coordinate editor access.
2. Compare the lowest practical layer counts for routing, returns, power integrity, temperature and cost. For long or multiple rails on four layers evaluate signals and local power on L1, ground on L2, distribution on L3 and signals with local pours on L4. If using two internal grounds, identify why each is needed and how power reaches the loads. Preserve a fixed stack. See [stack selection](references/stack-choice-zh.md).
3. Use `$pcb-current-check` on both outgoing and return paths. Plan constrained nets with `$pcb-routing` before delegating ordinary nets. Compare candidates against identical constraints. Refill copper and run [layer checks](scripts/audit_layer_use.py). Inspect real plane coverage, bottlenecks and possible redundant outer traces. For a lower layer count, restore connectivity and ground before comparing.
4. Finish authorized routing with short clean paths, 45-degree bends or tangent arcs. Remove overlaps, sharp corners and needless detours while preserving sensing and timing structures. Add native curved teardrops where appropriate, refill and inspect the actual result with [trace checks](scripts/audit_trace_finish.py) and [finishing rules](references/routing-finish-zh.md).
5. Use `$pcb-verify` to compare requirements, circuit behavior, assembly and actual geometry. Correct authorized defects, rerun affected checks and separate remaining risks from missing evidence. Use `$pcb-fab-export` only for requested production outputs. Supply editable files, previews, measurements, limits, rationale and prototype checks.

## Simulation and evidence

When requested or needed to resolve a design risk, verify the revision, actual models, stack, operating conditions, probes and limits. Run supported cases independently. Use `pcb.cmd sim --config FILE --lang en` for English or `--lang zh` for Chinese. Use the same stimuli, endpoints and limits to compare revisions.

- [Circuit and thermal inputs](references/simulation-zh.md) cover `electrothermal`, `transient` and `si`. Check model ranges, waveform sampling, parasitics and channel assumptions.
- [3D inputs](references/3d-zh.md) cover `cfd3d`, `junction` and `em3d`. Distinguish board, case and junction temperature. Without reliable ports, deliver geometry only.
- [Enclosure and emissions](references/enclosure-emc-zh.md) cover `enclosure`, `natural`, `sparams`, `emc` and `conducted`. Separate fan and passive cases. Check geometry, ports and receiver network.
- [Immunity](references/immunity-zh.md) covers `rs`, `cs`, `esd`, `eft` and `surge`. Verify polarity, coupling paths, protection stress and test duration. Separate electrical limits from functional performance.

Deliver the report paths, assumptions, numerical margins, warnings and incomplete checks. Explain what requires hardware testing. Never use demonstration values as project data or infer certification from solver completion.
