# PCB Routing

**[English](instructions.en.md)** | [简体中文](SKILL.md) · [Setup](../../docs/setup.en.md)

Route layers and check impedance and returns. Follow the user's chosen language or infer it from their task. If unspecified and ambiguous, use `PCB_SKILL_LANG` then the Windows display language. Keep filenames, net names, units, numerical limits and original evidence intact.

Resolve directory junctions before finding the toolkit root above `skills`. If `.pcb/runtime.json` exists, run its `pcb.cmd` with `doctor`, `python`, `node`, `cli`, `route` or `sim` as appropriate. Preserve the working directory and use absolute paths. Run tools yourself and report any unavailable checks. Use the [script index](../pcb-design-workflow/scripts/README.md) for exact commands. Apply the [shared constraints](../pcb-design-workflow/references/constraints-zh.md) and [acceptance checks](../pcb-design-workflow/references/acceptance-zh.md) to the relevant scope. These detailed technical references are in Chinese. Explain their application in the user's language.

## Plan and route

Read existing locks, keepouts, tuning and partial routes. Identify actual dielectric thickness, copper weight, usable reference planes, cutouts, antipad rows and isolation boundaries. Plan power trunks and returns together. Reserve paths for high-speed pairs, switching loops, clocks, RF, Kelvin and feedback before buses and low-speed nets.

Trace each channel across protection, filters and series parts. Verify topology, endpoints, layer transitions, nearby return vias and continuous adjacent reference copper. Never bridge isolated returns. Calculate impedance with actual materials, mask, geometry and adjacent copper. Check pair breakout symmetry, skew, via environments, uncoupled lengths and delay budgets. Identify included package and via delay. Avoid tuning without a timing requirement.

## Compare candidates

Run [route_multilayer.py](scripts/route_multilayer.py) only for explicitly eligible whole nets with at least two pads and no existing traces, vias or zones. Use actual net and layer names. Keep partial nets for local edits. Example only for a board with internal reference planes.

```powershell
.\pcb.cmd route board.kicad_pcb --net '/LED' --net '/EN' --layers 'F.Cu,B.Cu' --engine both --passes 15 --timeout 180 --out trial-01
```

Compare FastRoute and Freerouting outputs in separate folders. Match hashes, protected geometry, allowed nets and layers. Compare connectivity, DRC, vias, length, return paths and readability. Reject lost constraints or collateral edits. Reopen the candidate in a full project copy.

## Finish and verify

Use the current budget for copper, barrel and pad sizing. Set zone priority, thermals, minimum width and clearance. Refill and inspect necks, islands, interrupted planes and actual via contacts. Clean authorized routes with straight runs, 45-degree bends or tangent arcs. Remove stubs and overlaps, preserve purposeful tuning and independent sense branches. Add suitable native curved teardrops and inspect real copper after refilling. Follow [finishing rules](../pcb-design-workflow/references/routing-finish-zh.md). Recheck each affected net and both sides.

## Simulation and evidence

When requested or needed to resolve a design risk, verify the revision, actual models, stack, operating conditions, probes and limits. Run supported cases independently. Use `pcb.cmd sim --config FILE --lang en` for English or `--lang zh` for Chinese. Use the same stimuli, endpoints and limits to compare revisions.

- [Circuit and thermal inputs](../pcb-design-workflow/references/simulation-zh.md) cover `electrothermal`, `transient` and `si`. Check model ranges, waveform sampling, parasitics and channel assumptions.
- [3D inputs](../pcb-design-workflow/references/3d-zh.md) cover `cfd3d`, `junction` and `em3d`. Distinguish board, case and junction temperature. Without reliable ports, deliver geometry only.
- [Enclosure and emissions](../pcb-design-workflow/references/enclosure-emc-zh.md) cover `enclosure`, `natural`, `sparams`, `emc` and `conducted`. Separate fan and passive cases. Check geometry, ports and receiver network.
- [Immunity](../pcb-design-workflow/references/immunity-zh.md) covers `rs`, `cs`, `esd`, `eft` and `surge`. Verify polarity, coupling paths, protection stress and test duration. Separate electrical limits from functional performance.

Deliver the report paths, assumptions, numerical margins, warnings and incomplete checks. Explain what requires hardware testing. Never use demonstration values as project data or infer certification from solver completion.
