# Pixel art and editable diagrams

Use the assignment language. Identify what the output should show and the required file format. Run the bundled scripts from the skill directory or use their full paths. Save results in the user's workspace. Include editable source when required and inspect the rendered output where possible.

## Pixel art and sprites

Choose a subject, pixel dimensions, palette and background. Work from a local reference supplied by the user or an original sketch. With Python and Pillow, the [pixel art tool](../scripts/pixel_art.py) can create a PNG icon, assemble equal-sized frames into a PNG sprite sheet or make a looping GIF. Check the silhouette and transparency at actual size. For animation, inspect frame order, anchor alignment and the transition back to the first frame. If Pillow is unavailable, use an available image editor. See the [pixel art guide and commands](pikselkunst.md).

## Editable draw.io diagrams

Identify steps, actors and connections in the supplied material. Use short action phrases for process nodes, questions for decisions and explicit conditions on outgoing branches. Flag assumptions that affect the diagram.

For a flowchart, use the [sample JSON model](../assets/kildearbeid.json) to specify a title, nodes and arrows. Run the [flowchart generator](../scripts/make_drawio.py) with Python to create an editable `.drawio` file. For class diagrams, follow the [UML generation instructions](uml-notasjon.md#generer-og-kontroller-diagrammet) so class compartments, inheritance arrows, diamonds and multiplicities remain editable.

```sh
python scripts/make_drawio.py assets/kildearbeid.json kildearbeid.drawio
```

Edit a copy of an existing file. Preserve the pages, positions, styles and connections the user wants to keep. Use the editor for multiple pages, layers or swimlanes. Open the result in draw.io when possible. Otherwise check the XML structure, arrows and node IDs, and state which visual checks you could perform.

## UML in PlantUML, Mermaid or draw.io

Define the system boundary and select a diagram type that answers the question. Follow the [UML notation guide](uml-notasjon.md) to read, model or review a class diagram. Supply an editable `.puml`, `.mmd` or `.drawio` file on request. Check names, symbols and multiplicity against the assignment. Verify message order in sequence diagrams and transition conditions in state diagrams.

Use the [class](../assets/klassediagram.puml), [sequence](../assets/innlevering-sekvens.puml) and [state](../assets/utkast-tilstand.mmd) examples for the relevant notation. For SVG or PNG, use the [local PlantUML exporter](../scripts/render_plantuml.py) with Java and an available PlantUML JAR, or a Mermaid renderer for Mermaid source. Supply the diagram source even when rendering is unavailable.
