# Changelog

Languages: **[English](CHANGELOG.en.md)** | [简体中文](CHANGELOG.md)　·　[Project home](README.en.md)

## [v1.1.1](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.1.1) · 2026-12-30

The installer now checks the Windows display language override and preferred language list before falling back to the installed UI language. This fixes English startup messages on Chinese desktops where Windows PowerShell uses English resources.

## [v1.1.0](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.1.0) · 2026-12-30

- All eight skills have bilingual descriptions, menu labels and operating instructions. Existing invocation names stay the same.
- The Windows installer and diagnostics detect the interface language. See [language settings and upgrade steps](docs/setup.en.md).
- All 16 analyses produce English and Simplified Chinese HTML pages with localized charts from one run. Added [bilingual regression checks](docs/validation.en.md). Tool versions and solver limits are unchanged.

## [v1.0.0](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.0.0) · 2026-12-30

First stable release for Windows x64 and KiCad 10. The development environment used Codex with GPT-6.3 Astra (`gpt-6.3-astra`).

### Installation and operation

- A single-file downloader and a complete project ZIP support double-click setup, per-project skill registration and a smaller installation for design and review.
- Setup detects the Codex CLI, KiCad, Python, Node.js, MCP, both routers, Java and simulation tools. It manages dependencies through a cache, local tool paths and isolated Python environments.
- Initial setup checks tools, starts the MCP backend and tests a six-layer sample board. It supports cache reuse, offline installation, component repair, name conflict checks and removal of this installation's skill junctions.
- `pcb.cmd` provides one interface to the tools. All eight skills include environment instructions, and two simulation launchers were updated. Drag a project folder onto `启动Codex.cmd` to open it with the CLI.

### Design and verification

- Eight Chinese-language skills cover schematic design, placement, routing, current capacity, review and manufacturing files. Start with `$pcb-design-workflow`.
- Compare FastRoute and Freerouting candidates and inspect six-layer revision evidence and pin regression results.
- Full setup supports 16 configurable analyses covering electrothermal behavior, transients, signal integrity, 3D airflow and junction temperature, electromagnetic modeling, broadband S-parameters, emissions and immunity.
- See [installation](docs/setup.en.md), [example prompts](docs/prompts.en.md), [regression results](docs/validation.en.md) and [credits and licenses](THIRD_PARTY.en.md).

The installer supports Windows x64 only. Tests used separate installation folders and synthetic examples. Coverage varies across Windows images, organizational policies, networks and proprietary device models. Production release and formal compliance require appropriate prototype testing.
