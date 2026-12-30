# Credits and third-party notices

Languages: **[English](THIRD_PARTY.en.md)** | [简体中文](THIRD_PARTY.md)　·　[Project home](README.en.md)

The [project license](LICENSE) is MIT. Retain the applicable copyright and license notices. Third-party packages, tools, trademarks and user-supplied models remain subject to their own terms.

## Original workflow

The division of responsibilities across the eight skills and some KiCad scripts were adapted from [hminhphi/kicad-pcb-workflow](https://github.com/hminhphi/kicad-pcb-workflow/tree/7d457ccd2f8246f9cb9e9ef71db79e9de0bae45d). The repository retains the [original MIT notice](licenses/hminhphi-MIT.txt). The SM3 example in the historical notes comes from the upstream project.

This project rewrote the instructions and interface text for Chinese-language tasks. It added stackup and routing reviews, connectivity checks across revisions, multilayer power calculations, comparisons between two routers, simulation scripts, examples and tests. The community edition removes personal installation paths and allows external dependencies to be located separately. The MCP script bridge uses an explicitly configured trusted service endpoint.

## Design references

- [IxTechCrypto/kicad-skills](https://github.com/IxTechCrypto/kicad-skills) informed specialized design reviews. [Potapovrg/kicad-skill](https://github.com/Potapovrg/kicad-skill) informed modeling. The repository retains the [IxTechCrypto license](licenses/IxTechCrypto-LICENSE.txt) and [Potapovrg license](licenses/Potapovrg-LICENSE.txt).
- [zhbi98/pcb-layout-design](https://github.com/zhbi98/pcb-layout-design) served as a reference for layout questions. The [source notes in Chinese](skills/pcb-design-workflow/references/sources-zh.md) explain which ideas were used. This repository excludes that project's source code and manuals.
- [KiBot](https://github.com/INTI-CMNB/KiBot), [InteractiveHtmlBom](https://github.com/openscopeproject/InteractiveHtmlBom), [KiKit](https://github.com/yaqwsx/KiKit) and the [PCB design checklist](https://github.com/grosdode/PCB-design) informed revision comparisons, assembly reviews and inspection methods. This project implements its own local checks without embedding code from those projects. See the [review notes in Chinese](skills/pcb-design-workflow/references/acceptance-zh.md) and [reference file identifiers](skills/pcb-design-workflow/references/github-review.json).

## External software

The repository and release ZIP distribute the workflow, installer source, configuration and examples. During setup, software comes from upstream sources specified in the [dependency lock file](installer/dependencies.lock.json). See the [setup guide](docs/setup.en.md) for versions and commands. Upstream software, fonts and downloaded dependencies keep their own licenses. The MIT license covers the applicable project content only. The distribution excludes model weights, login information, proprietary vendor models and full IEC standards.

- [OpenAI Codex](https://github.com/openai/codex), [KiCad](https://www.kicad.org/download/windows/), [Python](https://www.python.org/downloads/release/python-31411/), [Node.js](https://nodejs.org/dist/v24.24.0/) and [KiCad MCP](https://github.com/mixelpixx/KiCAD-MCP-Server/releases/tag/v2.10.0). The lock file lists versions, sources and hashes for Python packages. MCP uses the upstream `package-lock.json` for that release.
- [FastRoute](https://github.com/parisxmas/fastroute/releases/tag/v0.2.0), [Freerouting](https://github.com/freerouting/freerouting/releases/tag/v2.6.0) and [Eclipse Temurin JRE](https://github.com/adoptium/temurin25-binaries/releases/tag/jdk-25.0.5.1%2B2).
- [ngspice](https://ngspice.sourceforge.io/), [7-Zip](https://www.7-zip.org/), [conda-forge](https://conda-forge.org/), [openEMS](https://github.com/thliebig/openEMS-Project/releases/tag/v0.0.36) and [FDS and Smokeview](https://github.com/firemodels/fds/releases/tag/FDS-6.11.2).
- [Noto Sans CJK SC 2.004](https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004) is the fallback font for Chinese plots. Setup saves the [SIL Open Font License](https://github.com/notofonts/noto-cjk/blob/Sans2.004/LICENSE) alongside the downloaded font.
