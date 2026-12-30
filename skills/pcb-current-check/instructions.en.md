# Power & Thermal

**[English](instructions.en.md)** | [简体中文](SKILL.md) · [Setup](../../docs/setup.en.md)

Check rail drop, via current and junction margins. Follow the user's chosen language or infer it from their task. If unspecified and ambiguous, use `PCB_SKILL_LANG` then the Windows display language. Keep filenames, net names, units, numerical limits and original evidence intact.

Resolve directory junctions before finding the toolkit root above `skills`. If `.pcb/runtime.json` exists, run its `pcb.cmd` with `doctor`, `python`, `node`, `cli`, `route` or `sim` as appropriate. Preserve the working directory and use absolute paths. Run tools yourself and report any unavailable checks. Use the [script index](../pcb-design-workflow/scripts/README.md) for exact commands. Apply the [shared constraints](../pcb-design-workflow/references/constraints-zh.md) and [acceptance checks](../pcb-design-workflow/references/acceptance-zh.md) to the relevant scope. These detailed technical references are in Chinese. Explain their application in the user's language.

## Establish the budget

For each rail record voltage range, continuous load, inrush or stall duration, simultaneous loads, current limiting, ambient conditions and allowable voltage drop and rise. Follow connector, fuse, reverse protection, switch, shunt, branch, via, load and return. Sum concurrent downstream loads. Include contacts and series devices separately.

Estimate uniform conductor resistance as ρ(T) × length / (effective width × copper thickness), drop as IR and loss as I²R. Inspect real necks, thermal spokes, branch imbalance, barrel plating and temperature dependence. Verify Kelvin connections, thermal vias, stencil windows, plugging and assembly constraints. Keep electrical conduction and heat transfer calculations separate.

## Multilayer DC analysis

Inspect actual nets, pads and layers with `net_pads.py`. Use [multilayer_dc.py](scripts/multilayer_dc.py) with the confirmed stack. Replace all demonstration values.

```powershell
.\pcb.cmd python .\skills\pcb-current-check\scripts\multilayer_dc.py board.kicad_pcb cases.json --res 0.05 --out dc-01
```

```json
{"temperature_C":20,"plating_um":25,"cases":[
 {"name":"feed","net":"/VIN","ref":"J1.1","terminals":{"J2.1":-2},"limits":{"drop_mV":40,"loss_W":0.12,"barrel_A":2.5}},
 {"name":"return","net":"/GND","ref":"J1.2","terminals":{"J2.2":2}}]}
```

Use exact net names. Positive injects and negative withdraws current. The zero-potential reference balances the remainder. Each space-separated terminal receives the stated current. Check actual copper and dielectric thickness and finished hole plating. Refill, discretize filled copper, traces, arcs and pads and check barrel spans and effective contacts.

Read `dc.json`, signed `terminal_mV`, worst drop, total copper loss, segment current and residuals. Use project limits only. Halve the grid pitch for critical cases and compare voltage, current sharing and hot spots. Record narrow gaps lost at coarse resolution and assumptions for slots, backdrilling, filled vias and contact faces. This fixed-temperature DC estimate requires separate thermal and transient checks for junction and protection margins.

## Simulation and evidence

When requested or needed to resolve a design risk, verify the revision, actual models, stack, operating conditions, probes and limits. Run supported cases independently. Use `pcb.cmd sim --config FILE --lang en` for English or `--lang zh` for Chinese. Use the same stimuli, endpoints and limits to compare revisions.

- [Circuit and thermal inputs](../pcb-design-workflow/references/simulation-zh.md) cover `electrothermal`, `transient` and `si`. Check model ranges, waveform sampling, parasitics and channel assumptions.
- [3D inputs](../pcb-design-workflow/references/3d-zh.md) cover `cfd3d`, `junction` and `em3d`. Distinguish board, case and junction temperature. Without reliable ports, deliver geometry only.
- [Enclosure and emissions](../pcb-design-workflow/references/enclosure-emc-zh.md) cover `enclosure`, `natural`, `sparams`, `emc` and `conducted`. Separate fan and passive cases. Check geometry, ports and receiver network.
- [Immunity](../pcb-design-workflow/references/immunity-zh.md) covers `rs`, `cs`, `esd`, `eft` and `surge`. Verify polarity, coupling paths, protection stress and test duration. Separate electrical limits from functional performance.

Deliver the report paths, assumptions, numerical margins, warnings and incomplete checks. Explain what requires hardware testing. Never use demonstration values as project data or infer certification from solver completion.
