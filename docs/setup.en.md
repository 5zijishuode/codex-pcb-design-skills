# Install and use the toolkit on Windows

Languages: **[English](setup.en.md)** | [简体中文](setup.md)　·　[Project home](../README.en.md)

Use Windows 10 or 11 x64, a local NTFS folder and Windows PowerShell 5.1. On a clean machine, the first full setup downloads about 1.9 GB. Allow 12 GB for tools, Python packages, the MCP build cache and KiCad libraries. Setup can start without Python, Node.js, Java, Git or winget. It reuses compatible tools to reduce downloads.

## Language and upgrades

- Setup and the report launcher detect Windows display language. Chinese locales use Simplified Chinese. Other locales use English. The eight skills follow an explicit language request first, then the language of the task. Their names stay the same and their Codex menu labels show both languages.
- Use `.\setup.cmd -Language en` or `.\setup.cmd -Language zh` for one run. With the downloaded single file, put `-Language en` or `-Language zh` first. Run `.\pcb.cmd sim --demo --lang en` or `--lang zh` to select the initial report page. These options override `$env:PCB_SKILL_LANG = 'en'` or `'zh'` for that command. Set the variable to `'auto'` to resume detection. No global setting changes.
- Open `report.html` and select **English** or **简体中文**. Keep the entire output folder together. Both pages and their localized charts use the same calculation. Machine-readable keys, original solver logs and user data are preserved. Some technical references and engineering audit scripts remain in Chinese.
- **Upgrading from v1.0.0 or v1.1.0** · Back up your projects. In the old installation run `.\setup.cmd -Uninstall` to unlink its skills, then install v1.1.1 in its own folder. Reuse the same `-SkillsDir` for project-specific installations. Existing unrelated skills are protected. To keep the previous installation linked, use a different project-specific skills folder instead.

## Choose an installation method

### Install in your user profile

1. Download `Install-Codex-PCB-v1.1.1.cmd` from the [v1.1.1 release](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.1.1). Check the file against `SHA256SUMS.txt` on the same page. Run installers only from a trusted source.
2. Double-click the file. It downloads and verifies the matching ZIP and installs the toolkit in `%LOCALAPPDATA%\CodexPCB\Codex-PCB-v1.1.1`. On a repeat run, the installer checks existing source files against the archive. If it finds local edits, it preserves them and stops.
3. Wait for `Codex Skills 8/8` and `Ready`. Start a new Codex conversation and type `$pcb-design-workflow` followed by your task. Without the desktop app, drag a project folder onto `启动Codex.cmd` in the installation folder. Sign in with your own account when prompted.

### Choose a different drive

From the same release, download `Codex-PCB-v1.1.1-windows-x64.zip`. **Extract the entire ZIP** to a permanent folder such as `D:\PCB`. In the folder containing `README.md`, double-click `setup.cmd` or `一键安装.cmd`. Keep the folder in place because the skills use directory junctions to reach their scripts and examples.

Choose one of these methods. The ZIP includes scripts, rules and examples. Setup downloads external tools on first use. The installer is unsigned. Review the scripts according to your organization's policy. Leave security software enabled and keep the system execution policy in place.

## Give Codex a first task

> $pcb-design-workflow Run the tool checks, then review a copy of my KiCad project. Check the schematic, placement, stackup, power distribution, return paths and routing. Identify risks to circuit operation and assembly. Propose improvements first and leave the original files unchanged. Explain the findings in English.

[More design and simulation prompts](prompts.en.md) · [Reproduce the six-layer review and simulations](validation.en.md)

Codex runs tools, reopens the project and explains the results. The development environment used GPT-6.3 Astra (`gpt-6.3-astra`). Setup leaves the model selection in your current Codex session unchanged. It provides no model or account, and it cannot sign in or purchase services for you.

## How setup works

1. Setup checks all eight skill sources and looks for naming conflicts in `$HOME\.agents\skills` and the legacy `$HOME\.codex\skills`. A skill from another installation with the same name blocks registration. An explicit `-SkillsDir` limits the check to that destination. The single-file installer fetches the project ZIP before this step.
2. An official embedded Python distribution starts an isolated setup environment. Setup searches installed commands, environment variables, the registry and tool folders. A compatible KiCad installation needs version 10.0.x, 64-bit CPython 3.11, pcbnew and pip. Otherwise setup extracts a separate KiCad distribution with libraries and leaves the system installation intact.
3. Setup downloads dependencies from upstream URLs in the [lock file](../installer/dependencies.lock.json). It checks file size and SHA-256 before extraction or local pip installation. For MCP, it uses the pinned source package's npm lock file, checks HTTPS origins and SHA-512 integrity fields, and disables installation lifecycle scripts. Tools are built in temporary folders before they move into place.
4. Setup tests commands, Python modules, fonts, routers, the MCP backend and the selected solvers. It runs DRC and pin checks on a six-layer board. After these checks, it creates eight directory junctions and verifies their targets. It reuses valid links and rolls back newly created links if registration fails.
5. `pcb.cmd` sets paths for each child process. Setup leaves the system PATH, system Python, global npm packages, Codex settings and other projects unchanged. No persistent HTTP service starts by default. For interactive editing, follow the skill instructions to run `pcb.cmd mcp` or the local-only `pcb.cmd bridge`. Stop the service after use.

## Included tools

| Task | Both Core and Full |
|---|---|
| Codex and setup | An existing Codex CLI or standalone 0.180.0. Setup uses Python 3.14.11 and fetches 7-Zip 26.06 when needed. |
| Schematics, boards and manufacturing | KiCad 10.0.8, kicad-cli, symbols, footprints and 3D model libraries. Reused KiCad installations supply their own libraries. Provide any custom libraries with the project. |
| Automation and interactive editing | An isolated environment based on KiCad Python, Node.js 24.24.0 and KiCad MCP 2.10.0. Compatible existing Node.js versions 22, 24 and 26 need npm. |
| Geometry and multilayer current analysis | NumPy 2.4.6, Shapely 2.2.0, PyMuPDF, Pillow, SciPy 1.17.1 and PyAMG 5.4.1. If no Chinese font is available, setup obtains Noto Sans CJK SC 2.004 for local use. |
| Autorouting | FastRoute 0.2.0, Freerouting 2.6.0 and Java 25. Reopen each candidate and check unconnected items and DRC results. |

| Task | Additional tools in Full |
|---|---|
| Electrothermal analysis, signal integrity, transients and immunity | scikit-rf, pandas, ngspice 41, spicelib and Matplotlib |
| 3D airflow, junction temperature and enclosure cooling | lbmpy, pystencils, Numba, FDS 6.11.2 and Smokeview 6.11.3 |
| Model extraction, broadband S-parameters and electromagnetic analysis | openEMS 0.0.36 and CSXCAD 0.6.3, with NumPy 1.26.4, SciPy 1.13.1 and h5py in a separate process |

For a real design, provide component data, constraints, models, operating conditions and acceptance limits. The examples test the tools. Product behavior and compliance require separate verification. See [validation results](validation.en.md) and [upstream sources](../THIRD_PARTY.en.md).

## Common commands

Run these in PowerShell from the installation folder, or ask Codex to run them for you.

| Command | Purpose |
|---|---|
| `.\setup.cmd -WhatIf` | Preview setup and check skill conflicts without downloading or writing files |
| `.\setup.cmd -Profile Core` | Configure design, review, both routers and multilayer power analysis |
| `.\setup.cmd -Profile Full` | Install everything or add simulation tools to Core. This is the double-click default. |
| `.\setup.cmd -SkillsOnly` | Register the eight skills with a manually configured environment |
| `.\setup.cmd -Check` or `.\pcb.cmd doctor` | Show installed tools and skill status |
| `.\pcb.cmd doctor --review` | Also start the MCP backend and run the six-layer regression test |
| `.\pcb.cmd codex` | Open the Codex CLI and sign in if prompted |
| `.\pcb.cmd review` | Reproduce the sample board review in a temporary folder |
| `.\pcb.cmd sim --demo` | Run the basic simulation group and save results under `reports` |
| `.\pcb.cmd --help` | List commands for routing, project scripts, MCP and other tools |
| `.\setup.cmd -Offline -Repair ngspice` | Rebuild the managed ngspice installation from the local cache and recheck the environment |
| `.\setup.cmd -Uninstall` | Remove only the skill junctions that point to this installation |

### Custom locations

```powershell
.\setup.cmd -SkillsDir 'E:\Board\.agents\skills' -ToolsDir 'E:\PCBTools' -CacheDir 'E:\PCBCache'
```

- `-SkillsDir` registers skills in the specified folder only. Use it for a project with a conflicting global skill. Pass the same path for reinstallation, repair or removal. Keep directory junctions out of source control.
- `-ToolsDir` selects a separate tool folder. On first use, `PCB_SKILL_TOOLS` can also point to a compatible directory. The default is `tools` in the repository. Setup saves the resolved tool path after success. The default cache is `.pcb\cache`. Pass the same `-CacheDir` each time you need a custom cache.
- Setup recognizes explicit paths such as `KICAD_CLI`, `KICAD_PYTHON`, `KICAD_MCP_SERVER`, `FASTROUTE_EXE`, `FREEROUTING_JAVA`, `FREEROUTING_JAR` and `PCB_SKILL_FONT`. Use trusted locations. Run `.\pcb.cmd env` to inspect the paths in use.

### Offline setup

1. On a connected machine, extract a fresh copy of the project. Run the following command to populate the cache. `-Isolated` uses the local tool folder and ignores external KiCad, Node.js, Java, Codex CLI and font installations.

   ```powershell
   .\setup.cmd -Isolated -CacheDir 'E:\PCBCache' -SkillsDir 'E:\Staging\.agents\skills'
   ```

2. Copy the project ZIP and the complete cache, including its `npm` subfolder, to the target machine of the same architecture. Extract the ZIP there. Leave `.pcb\runtime.json` and virtual environments on the original machine so setup can recreate paths, junctions and Python environments locally.
3. In the extracted folder on the target machine, run the command below. Adjust the cache path if necessary. An online model still requires network access and an account.

   ```powershell
   .\setup.cmd -Offline -Isolated -CacheDir 'E:\PCBCache'
   ```

## Troubleshooting

| Symptom | Action |
|---|---|
| Another skill has the same name | Check the reported path. Keep the existing version by choosing a project-specific `-SkillsDir`. When migrating from an older installation, back up custom work and run `.\install.ps1 -Uninstall` in the old folder to unlink its skills first. |
| Download interrupted or checksum failed | Check connectivity and disk space, then run the same installer again. Verified cached files are reusable. Servers that support range requests allow resuming. Setup refuses to execute files that fail verification. If an upstream archive changed, check for a new release. |
| Setup window shows an error | Check `.pcb\install.log` and `.pcb\health.json`. Early bootstrap errors may appear only in the window. Try a shorter local path for long-path errors. Follow your administrator's guidance for policy restrictions. |
| Conflicting or damaged tool folder | Setup preserves unmanaged folders. Select an empty `-ToolsDir` or rebuild a managed component with `-Repair` and its directory name, such as `python`, `kicad-mcp-2.10.0` or `openEMS`. Setup keeps the old copy in a folder with `.previous-` in its name. |
| Skills missing in a new conversation | Run `.\pcb.cmd doctor` to check all eight junctions. Verify that Codex is running under the right user and project, then restart Codex if needed. |
| Simulation reports a limit violation | Exit code 1 indicates an exceeded limit. Code 2 indicates incomplete verification or invalid input. The immunity demo deliberately exceeds the surge limit. See [validation results](validation.en.md). |

You can retain the tools after unlinking the skills. Before reclaiming space, back up projects, settings and reports and check for shared tool or cache folders. Setup preserves these files. Use trusted projects, SPICE netlists, device models and scripts. Remove local paths and sensitive component data before sharing logs or reports.
