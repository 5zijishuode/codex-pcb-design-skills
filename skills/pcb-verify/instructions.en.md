# PCB Verification

**[English](instructions.en.md)** | [简体中文](SKILL.md) · [Setup](../../docs/setup.en.md)

Check ERC, DRC, connectivity and assembly risks. Follow the user's chosen language or infer it from their task. If unspecified and ambiguous, use `PCB_SKILL_LANG` then the Windows display language. Keep filenames, net names, units, numerical limits and original evidence intact.

Resolve directory junctions before finding the toolkit root above `skills`. If `.pcb/runtime.json` exists, run its `pcb.cmd` with `doctor`, `python`, `node`, `cli`, `route` or `sim` as appropriate. Preserve the working directory and use absolute paths. Run tools yourself and report any unavailable checks. Use the [script index](../pcb-design-workflow/scripts/README.md) for exact commands. Apply the [shared constraints](../pcb-design-workflow/references/constraints-zh.md) and [acceptance checks](../pcb-design-workflow/references/acceptance-zh.md) to the relevant scope. These detailed technical references are in Chinese. Explain their application in the user's language.

## Collect reproducible evidence

Start read-only on a copy. Record project revision, hashes, variants and baseline exclusions. Use the workflow scripts `check_reports.py`, `review_design.py` and `design_evidence.py` for applicable checks. Select the matching input mode.

```text
python check_reports.py P.kicad_pro --out review-01
python check_reports.py P.kicad_sch --mode sch --out review-sch
python check_reports.py P.kicad_pcb --mode pcb --out review-pcb
```

Read all ERC sheet violations. Inspect drivers, input power, hidden pins, floating nodes and intentional no-connects. Run DRC with `--refill-zones` and `--severity-all`. Include schematic parity for complete projects. Report errors, warnings, exclusions, ignored checks and unconnected items separately. Distinguish baseline from introduced problems. Missing files mean unverified scope.

## Check three perspectives

1. Trace requirements to designators, net names, actual pads, ratings, startup, connector mapping, polarity and variants. Compare against independent endpoint expectations. A missing pad needs investigation even if a report is clean.
2. Reopen refilled copper. Inspect trace width, length, layer use, reference transitions, ground connectivity, islands, bottlenecks, teardrops, return current and pair geometry. Match candidate and input hashes in `summary.json`. Re-run full checks in a complete project copy. Read `dc.json` and compare equivalent loads, mesh and budgets.
3. Inspect front, back and individual layers. Check mounting, connectors, height, test access, orientation, underside pins, stencil and legibility. Cross-check assembly fields and DNP against BOM and placement outputs.

Rank findings by function and fabrication impact. Include location, reference, net, layer, measurement, limit source and suggested remedy. Distinguish confirmed issues, missing evidence and optional improvements. Make changes only when authorized and retest after revisions.

## Simulation and evidence

When requested or needed to resolve a design risk, verify the revision, actual models, stack, operating conditions, probes and limits. Run supported cases independently. Use `pcb.cmd sim --config FILE --lang en` for English or `--lang zh` for Chinese. Use the same stimuli, endpoints and limits to compare revisions.

- [Circuit and thermal inputs](../pcb-design-workflow/references/simulation-zh.md) cover `electrothermal`, `transient` and `si`. Check model ranges, waveform sampling, parasitics and channel assumptions.
- [3D inputs](../pcb-design-workflow/references/3d-zh.md) cover `cfd3d`, `junction` and `em3d`. Distinguish board, case and junction temperature. Without reliable ports, deliver geometry only.
- [Enclosure and emissions](../pcb-design-workflow/references/enclosure-emc-zh.md) cover `enclosure`, `natural`, `sparams`, `emc` and `conducted`. Separate fan and passive cases. Check geometry, ports and receiver network.
- [Immunity](../pcb-design-workflow/references/immunity-zh.md) covers `rs`, `cs`, `esd`, `eft` and `surge`. Verify polarity, coupling paths, protection stress and test duration. Separate electrical limits from functional performance.

Deliver the report paths, assumptions, numerical margins, warnings and incomplete checks. Explain what requires hardware testing. Never use demonstration values as project data or infer certification from solver completion.
