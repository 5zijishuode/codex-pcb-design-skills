# Example prompts for Codex

Languages: **[English](prompts.en.md)** | [简体中文](prompts.md)　·　[Project home](../README.en.md)

Paste a prompt into Codex with a project path, an archive or the current workspace. If several revisions are present, identify the board and revision. Use your own dimensions, current limits and operating conditions. Ask for an English summary if a tool produces a report in Chinese.

## Try the installation

> $pcb-design-workflow Check that you can run the installed tools. Run the self-checks and the bundled six-layer example. Explain in English which routing revision you would choose and why. List anything you could not verify. Leave my own projects untouched.

## Design a board from scratch

> $pcb-design-workflow Design a controller that receives sensor signals. The attached requirements define the supply range, interfaces and mechanical outline. Start with the power tree and part selection, then draw the schematic and PCB. Cite the sources for critical pin assignments and explain how layer count affects cost. Deliver editable files, assembly previews and a test checklist. Group any unresolved questions that affect the circuit into one message.

## Complete a PCB from an existing schematic

> $pcb-design-workflow Complete the PCB from the current schematic. Preserve locked holes and connectors. Prioritize power distribution, return paths, decoupling and cooling. Clean up routing, reference designators and silkscreen. Inspect both sides, compare the board with the schematic and check for unconnected items. Save the new revision in a separate folder.

## Review without editing

> $pcb-design-workflow Review the current project in read-only mode. Rank the three issues most likely to affect operation or fabrication. For each, give the reference designator, net, layer, location and evidence. Check readability, return paths, clearance, assembly orientation and manufacturing risks. Separate confirmed defects, missing evidence and optional improvements.

## Compare revisions

> $pcb-design-workflow Fix the confirmed issues on a copy and preserve the interface definitions. Compare critical pins, footprints, do-not-populate (DNP) settings, minimum trace widths, vias and return paths across revisions. Recalculate temperature rise and voltage drop under identical conditions. Summarize before-and-after results and any new risks.

## Investigate a fault or run a simulation

### Intermittent resets

> $pcb-design-workflow The board sometimes resets when the relay switches. Trace possible interference through power, ground, the reset line and external cables. Use the available data to choose switching transient, EFT or other relevant analyses. Show the worst affected node, waveforms and recommended changes. State assumptions for missing models and list what needs an oscilloscope or a lab test.

### Interface protection

> $pcb-design-workflow Evaluate ESD and surge exposure at the external interfaces. Check downstream pin voltage, protection device current and energy for both polarities. Cite the limits, quantify any excess and list the conditions the analysis did not cover.

### Cooling and junction temperature

> $pcb-design-workflow Use the actual power dissipation, fan data and enclosure drawings to compare worst-case fan cooling and natural convection. Report board and junction temperatures for the same chip. Explain airflow, boundary conditions and where we need measurements.

## Prepare manufacturing files

> $pcb-design-workflow Check the selected fabricator's rules, polarity, test points and assembly variants for this revision. Generate and reopen the Gerbers, drill files, BOM, pick-and-place data and assembly previews. List outstanding issues. Do not place an order.

## Read the report

Confirm the revision first. Then check the highest risk, its location, the evidence and what still needs testing. A completed simulation means the solver finished. A measurement without a specified limit has a value but no pass or fail verdict. See [validation results](validation.en.md) for examples.
