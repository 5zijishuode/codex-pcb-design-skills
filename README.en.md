# Codex PCB Design and Verification Toolkit

Languages: **[English](README.en.md)** | [简体中文](README.md)

**[Release v1.1.0](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.1.0)** · [Windows installer](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.0/Install-Codex-PCB-v1.1.0.cmd) · [Project ZIP](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.0/Codex-PCB-v1.1.0-windows-x64.zip) · [Changelog](CHANGELOG.en.md)

Describe the board you need or open an existing **KiCad 10** project. With one entry point, `$pcb-design-workflow`, Codex can use eight skills to draw schematics, place and route components, review revisions, run simulations and prepare manufacturing files.

**Development model**　GPT-6.3 Astra (`gpt-6.3-astra`) in Codex

**Tested on**　Windows x64 · KiCad 10.0.8 · KiCad Python 3.11　·　[MIT license](LICENSE)

[Setup and troubleshooting](docs/setup.en.md) · [Example prompts](docs/prompts.en.md) · [Six-layer case study](examples/design-review/case-study.en.md) · [Validation results](docs/validation.en.md) · [Credits](THIRD_PARTY.en.md)

## Get started on Windows

Use Windows 10 or 11 x64. A full installation on a clean machine downloads about 1.9 GB. Allow 12 GB of free disk space. The installer reuses compatible tools when available.

| Installation method | What to do |
|---|---|
| Double-click installer | Download [Install-Codex-PCB-v1.1.0.cmd](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.0/Install-Codex-PCB-v1.1.0.cmd), verify it against [SHA256SUMS.txt](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.0/SHA256SUMS.txt) and double-click it. It installs under `%LOCALAPPDATA%\CodexPCB\Codex-PCB-v1.1.0`. |
| Choose a drive or folder | Download the [project ZIP](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.0/Codex-PCB-v1.1.0-windows-x64.zip), **extract all files** to a permanent local folder and double-click `setup.cmd` or `一键安装.cmd`. |
| Use a Git checkout | From the repository root at the release tag, run `.\setup.cmd`. For design and review without the optional simulation tools, run `.\setup.cmd -Profile Core`. |

Setup checks for skill name conflicts, configures missing tools and runs a design rule check (DRC) and a pin connectivity test on a sample board. Once you see **Codex Skills 8/8** and **Ready**, start a new Codex conversation. If you use the CLI, drag your project folder onto `启动Codex.cmd` and sign in when prompted.

> Keep the installation folder in place. The skills link to files inside it. Both downloads fetch pinned third-party tools from their upstream sources during setup. See the [setup guide](docs/setup.en.md) for offline installation, tool versions and troubleshooting.

### Try a design task

Open your project in Codex or provide its path, then paste this prompt.

```text
$pcb-design-workflow Complete the PCB from the current schematic.
Keep the board outline, mounting holes and locked connectors in place.
Explain the layer stack, power distribution, return paths and critical component placement.
Work on a copy. Place components, route the board and refill copper zones.
Check both silkscreen layers, polarity, assembly clearances and fabrication limits.
Run ERC and DRC and compare the schematic with the PCB. Simulate the highest risks,
fix issues and repeat the checks. Deliver the editable project, previews, an English
report and a list of items that need testing on a prototype.
```

For a review, ask for a **read-only inspection ranked by risk**. For troubleshooting, describe the symptom, such as a controller resetting when a relay switches. Screenshots support a visual review. Accurate measurements require the source project.

The eight skills follow the language of your request. Setup and reports detect your Windows display language. Switch languages at the top of any new HTML report, even offline. [Language settings and upgrades](docs/setup.en.md)

## What can a clean DRC miss?

In the six-layer example, KiCad found no DRC errors on the original board. The project still required a wider trace on `SIG0`. Widening it in place introduced a clearance violation. Moving a bend on an inner layer solved both problems.

| Revision | Minimum SIG0 width | DRC errors | Review finding |
|---|---:|---:|---|
| Original | 0.20 mm | 0 | Below the project's 0.25 mm target |
| Wider trace only | 0.25 mm | 1 | Clearance to a SIG2 via fell to 0.1857 mm, below the 0.20 mm minimum |
| Bend moved and silkscreen updated | 0.25 mm | 0 | No unconnected items, both vias retained and about 0.085 mm of added length |

[Explore the three editable boards](examples/design-review/case-study.en.md) · [Reproduce the checks](docs/validation.en.md)

| KiCad front view | Six-layer electrothermal example |
|:---:|:---:|
| ![Front view of the routing test board](examples/design-review/top.png) | ![Temperature by layer on a separate six-layer power board](docs/images/temperature.en.png) |

The two images show different synthetic examples. Set dimensions and limits for your own design.

## What the workflow checks

- **Circuit function.** Follow each requirement from datasheet pins to schematic nets and footprint pads. Review power, startup, reset, debugging, communications and protection. Track missing data, exceeded limits and bench tests separately.
- **Placement and routing.** Compare stackups and reference planes. Inspect decoupling loops, return paths at layer changes, inner-layer bottlenecks, copper losses and voltage drop. Compare FastRoute and Freerouting candidates on the nets you allow them to route.
- **Assembly and readability.** Inspect schematic sheets, routed layers and filled copper. Check detours, teardrop fills, reference designators, orientation, polarity and obscured markings. Give electrical and mechanical constraints priority over visual alignment.
- **Revision history.** Keep the source intact and work in separate revision folders. Record input hashes, measurements, affected nets and test results. Check assembly variants, BOMs, pick-and-place coordinates and fabrication layers against each other.

## The eight skills

The links below open the English instructions. The same eight skill names work in both languages.

| Skill | Responsibility |
|---|---|
| [pcb-design-workflow](skills/pcb-design-workflow/instructions.en.md) | Select the steps for new designs, ongoing work, reviews, revisions, simulations or manufacturing deliverables |
| [kicad-mcp](skills/kicad-mcp/instructions.en.md) | Detect tools, read and write projects, handle edit conflicts and reopen saved files for verification |
| [pcb-schematic](skills/pcb-schematic/instructions.en.md) | Select parts, draw schematics, map pins to pads and check netlists |
| [pcb-placement](skills/pcb-placement/instructions.en.md) | Plan functional blocks, mechanical clearances, component positions and heat paths |
| [pcb-routing](skills/pcb-routing/instructions.en.md) | Route multilayer boards, inspect copper and reference planes, handle differential pairs and high-speed channels, and compare autorouter results |
| [pcb-current-check](skills/pcb-current-check/instructions.en.md) | Evaluate supply and return paths, vias, voltage drop, heating, junction temperature and protection margins |
| [pcb-verify](skills/pcb-verify/instructions.en.md) | Run ERC and DRC, check schematic-to-board consistency, compare geometry and assembly data, and review simulation evidence |
| [pcb-fab-export](skills/pcb-fab-export/instructions.en.md) | Generate and verify Gerbers, drill files, BOMs, placement data and the manufacturing package |

## 16 optional analyses

| Area | Analyses | Technical guide in Chinese |
|---|---|---|
| Circuits and signals | Coupled electrothermal analysis, switching transients, signal integrity and eye diagrams | [Circuits and heating](skills/pcb-design-workflow/references/simulation-zh.md) |
| Thermal and 3D models | 3D airflow with steady-state junction temperature, transient junction temperature, 3D electromagnetic model extraction from PCB geometry | [3D models](skills/pcb-design-workflow/references/3d-zh.md) |
| Enclosures and emissions | Turbulent forced airflow, natural convection, broadband S-parameters, radiated emissions, conducted emission spectra | [Enclosures and EMC](skills/pcb-design-workflow/references/enclosure-emc-zh.md) |
| Immunity | Radiated RF, conducted RF, electrostatic discharge (ESD), electrical fast transients (EFT/burst), combination-wave surge | [Immunity and protection](skills/pcb-design-workflow/references/immunity-zh.md) |

Codex interprets requirements, runs the tools and explains the evidence. KiCad, local analysis scripts and solvers such as ngspice, openEMS and FDS produce the numerical results. The workflow uses the model selected in your current Codex session. The repository includes no model weights, credentials, API keys or third-party binaries.

> **Verification limits**　A board file alone cannot establish schematic consistency. Simulations cover the conditions you model. Check startup, firmware behavior, actual cable assemblies and system-level EMC on hardware. Review the fabricator's process limits and unresolved issues before releasing a design for production.

## License and contributions

The project uses the [MIT license](LICENSE) and retains [upstream credits and notices](THIRD_PARTY.en.md). To report an issue, include a minimal sanitized project, tool versions and expected and actual results. Remove customer designs, restricted models, credentials and sensitive log entries before sharing.
