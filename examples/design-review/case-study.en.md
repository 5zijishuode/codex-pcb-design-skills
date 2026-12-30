# Six-layer routing case study

Languages: **[English](case-study.en.md)** | [简体中文](案例说明.md)　·　[Project home](../../README.en.md)

The first board had no KiCad DRC errors, yet its narrowest `SIG0` segment missed the project's 0.25 mm target. The three revisions below show how widening a trace can introduce a clearance issue and how moving a bend can resolve it.

| Editable PCB | Minimum SIG0 width | DRC errors | Finding |
|---|---:|---:|---|
| [01 · Original](01-基线/route6.kicad_pcb) | 0.20 mm | [0](drc-1.json) | Below the example's 0.25 mm target |
| [02 · Wider trace](02-只加宽有间距错误/route6.kicad_pcb) | 0.25 mm | [1](drc-2.json) | On an inner layer, clearance to a SIG2 via fell to 0.1857 mm. The minimum was 0.20 mm. |
| [03 · Bend moved and silkscreen updated](03-绕开过孔并补丝印/route6.kicad_pcb) | 0.25 mm | [0](drc-5.json) | The trace clears the via. This revision adds reference designators and a revision marking. It has zero warnings and zero unconnected items. |

![Front view of the third routing revision](top.png)

## Inspect the evidence

The DRC counts above link to KiCad's original JSON reports. For revision 03, compare the [routing geometry](geometry.md), [assembly fields](assembly.csv), [pin checks](review.md) and [front view](top.png). Some generated records are in Chinese. Use the [validation guide](../../docs/validation.en.md) to run the checks locally.

This synthetic board exercises routing and silkscreen checks only. The expected connections come from the original revision. The example has no product schematic, component models or prototype to establish circuit function. Its limits apply only to this test. **Do not send this example for fabrication.**
