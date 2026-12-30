# Validation results and reproduction steps

Languages: **[English](validation.en.md)** | [简体中文](validation.md)　·　[Project home](../README.en.md)

The release tests ran locally on Windows x64 with KiCad 10.0.8. They used synthetic boards and standalone circuits. See the [setup guide](setup.en.md) for tools and paths. Run the commands from the repository root.

## Bilingual checks in v1.1.0

After running the three complete demo groups below, run `.\pcb.cmd python .\tests\check_languages.py`. It checks language selection, HTML escaping, table values, localized charts and file links across all 16 tasks. `report.html` opens the selected language. `report.zh.html` and `report.en.html` remain available offline. The immunity test checks that both languages show the expected surge violation at both polarities.

## Installer checks for v1.0.0

- A separate installation used paths containing spaces and Chinese characters and ignored system tools. The tests covered KiCad 10.0.8, Python, both routers, the MCP backend and the solvers. Other runs covered Core with existing KiCad and Node.js installations, offline setup from cache and repeated setup.
- In an isolated Codex session, `skills/list` detected all eight skills through directory junctions. All eight were enabled with zero loading errors. Tests covered the CLI shipped with the desktop environment and the standalone CLI 0.180.0.
- `doctor` checks the current installation. Adding `--review` also starts the MCP Python backend and runs the six-layer regression test. The separate installer test uses temporary folders to exercise the lock file, cache verification, extraction paths, rollback, protection of existing folders, installation and removal.

```powershell
.\pcb.cmd doctor --review
.\pcb.cmd python .\tests\check_installer.py
```

These commands assume the one-click setup. If you configured KiCad Python manually, you can substitute that interpreter for `.\pcb.cmd python`.

## Review a board without simulation tools

```powershell
.\pcb.cmd review
```

1. The review runs native KiCad DRC and an independent geometry check on temporary copies of [three six-layer revisions](../examples/design-review/case-study.en.md). It compares input file hashes before and after reading the boards.
2. The original trace misses the width target. Widening it introduces a clearance violation. Moving a bend and adding reference designators leaves zero DRC errors, warnings or unconnected items. Only a PCB is available, so the review cannot compare it with a schematic.
3. The regression test checks eight endpoints. Changing the expected net for `J1.1` to `POWER` should produce a mismatch. A separate test asks about nonexistent pin `J1.77` and should report it as unverified. Establishing circuit function requires independent requirements and a prototype.
4. Inspect the [geometry report](../examples/design-review/geometry.md), [connectivity report](../examples/design-review/review.md) and [assembly fields](../examples/design-review/assembly.csv). Some records are in Chinese. The assembly table uses page coordinates. Do not feed it directly to a pick-and-place machine.

## Compare the two autorouters

The example selects three unrouted signal nets and protects the existing `POWER` trace. Run it with both routers installed.

```powershell
$out = Join-Path $PWD ('reports/route-' + [guid]::NewGuid().ToString('N'))
.\pcb.cmd route .\examples\routing\route6.kicad_pcb --net SIG0 --net SIG1 --net SIG2 --layers 'F.Cu,In2.Cu,In3.Cu' --engine both --passes 8 --timeout 150 --out $out
```

| Board | Unconnected items | Added length | Added vias | DRC errors |
|---|---:|---:|---:|---:|
| Input | 3 | — | — | 0 |
| FastRoute | 0 | 80.48 mm | 6 | 0 |
| Freerouting | 0 | 82.49 mm | 6 | 0 |

These results describe one run. Tool versions and search paths can change the routing. Candidates go into separate folders. Before choosing a result, check warnings, exclusions, schematic consistency, return paths in the filled copper and performance requirements. Choose nets, layers and widths for the actual project.

## Reproduce the 16 analyses

Use the Full profile for all three groups. To run a single task with the available tools, append `--only` and a task name from the table to the corresponding command, for example `--only transient`. Each run creates a separate folder under `reports/`. Start with `report.html`, then check `summary.json`, `inputs.json` and the solver logs.

```powershell
.\pcb.cmd sim --demo
.\pcb.cmd sim --config .\examples\demo\advanced.json
.\pcb.cmd sim --config .\examples\immunity\immunity.json
```

| Input | Tasks | Release test result |
|---|---|---|
| [Basic](../examples/demo/simulation.json) | `electrothermal`, `transient`, `si`, `cfd3d`, `junction`, `em3d` | 6 results, exit code 0 |
| [Enclosure and electromagnetics](../examples/demo/advanced.json) | `enclosure`, `natural`, `sparams`, `emc`, `conducted` | 5 results, exit code 0 |
| [Immunity](../examples/immunity/immunity.json) | `rs`, `cs`, `esd`, `eft`, `surge` | 5 results, exit code 1 because the surge example deliberately exceeds a limit |

Exit code **0** means the completed calculations found no known limit violations. Check warnings and measurements without limits. Code **1** means a limit was exceeded. Code **2** means a check could not be completed or an input was invalid. Each example describes its own circuit or board.

### Interpret the results

**Board temperature.** With the specified heat sources, convection and 25 °C ambient temperature, the electrothermal example produced a peak board temperature of about 72.09 °C. Chip junction temperature is a separate quantity.

**Two-port response.** The example excites one port at a time and samples 121 frequencies from 2 to 5 GHz. The plot shows S11 and S21. The passivity check covers the sampled frequencies only.

![S11 and S21 in the openEMS two-port example](images/network.en.png)

**Surge protection.** The example uses a ±500 V combination wave and 10 Ω of added series impedance. For both polarities, the downstream pin reached about 13.62 V in absolute value, roughly 5.62 V above the 8 V example limit. Review the device's dynamic clamping behavior and the physical current loop. The regression test expects to detect this violation, so the test can pass even when the simulated circuit exceeds its limit.

![Positive surge showing pin voltage, clamp voltage, protection branch current and injected current](images/surge.en.png)

### Run the regression tests

```powershell
.\pcb.cmd python .\tests\selftest.py
.\pcb.cmd python .\tests\check_3d.py
.\pcb.cmd python .\tests\check_advanced.py
.\pcb.cmd python .\tests\check_immunity.py
.\pcb.cmd python .\tests\check_immunity_report.py
```

The third and fifth scripts require the complete enclosure and immunity reports respectively. The first four scripts cover 10, 12, 18 and 23 numerical or boundary checks, for a total of 63. The fifth also checks file associations, input hashes, both polarities, actual pulse coverage and the expected violation. See the [reference results](reference-results.json). Small floating-point differences are possible across machines. Each script defines its own conditions and tolerances.

The examples use assumptions such as linear small-signal behavior, simplified thermal models, passive boards and port excitation. Consult the technical guides for model limits. Product EMC compliance and production readiness require separate evidence.
