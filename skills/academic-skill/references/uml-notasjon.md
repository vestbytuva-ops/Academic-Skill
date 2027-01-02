# Choose and use UML diagrams

<a id="velg-og-bruk-uml-diagram"></a>

Go to [reading](#les-et-klassediagram), [modeling](#lag-et-klassediagram), [notation](#notasjon-for-klassebokser-og-forbindelser) or [generation](#generer-og-kontroller-diagrammet). These legacy anchors remain valid for existing links.

| Question | Choose | Check |
| --- | --- | --- |
| Which classes exist, what do they store, and how are they related? | Class diagram | Members, inheritance and multiplicity at both ends. |
| What happens during one action? | Sequence diagram | Time runs down the page; follow messages and put important alternatives in an `alt` block. |
| When does an object change state? | State diagram | Name states by status and label transitions with events and, where needed, guards. |
| What actions and choices make up a workflow? | Activity diagram | Name actions with verbs and label branch conditions. |
| What does each actor want to accomplish? | Use-case diagram | Place use cases inside the system boundary and actors outside. |

<a id="les-et-klassediagram"></a>
## Read a class diagram

1. Say which part of the system it models. Relate each class to a kind of object; a `Kursressurs` might be a particular video lesson with its own title.
2. Read the class name at the top, attributes in the middle and operations at the bottom. Parentheses identify an operation. Interpret shown parameters, return types and visibility markers.
3. Follow the inheritance arrow toward the superclass. Distinguish inherited members from those added or overridden by the subclass. An abstract class may have attributes and implemented methods; instantiate its concrete subclasses. Look for italics or an explicit abstract marker.
4. Translate every connection into rules for real objects. Choose an object at one end, read the number at the other, then reverse direction. In `Henvisning "0..*" -- "1" Kilde`, each reference has one source and each source may have zero or more references. Explain what happens to parts when a whole is removed if there is a diamond.
5. Distinguish what the diagram states from assumptions about code or the domain. Flag unreadable or unlabeled ends and symbols. When teaching, let the student try reading a connection or placing a multiplicity before giving the answer if they want practice.

<a id="lag-et-klassediagram"></a>
## Model a class diagram

1. Start with the task, code or existing figure and choose an appropriate detail level. A conceptual model may need only relevant types, relationships and rules. Add signatures and visibility when modeling an implementation or when requested.
2. Give each class a clear noun. Use attributes for simple properties; use separate classes for concepts with independent identity, responsibilities or relationships. Follow the naming conventions of the task or code. Name operations for what they do. Choose types suited to values, such as `String` for a code with leading zeroes and `Boolean` for yes/no.
3. Use inheritance only when the subclass really is a kind of superclass. Move shared members into the superclass once and show added or overridden members on the subclass. Mark a superclass abstract when only its specializations may be instantiated.
4. Use an association for related objects, aggregation for an independent part/whole relationship worth showing, and composition for exclusive ownership where parts still belonging to the whole are removed with it. Let ownership and lifecycle rules determine the symbol.
5. Set minimum and maximum in both directions independently. Ask whether either object may exist without a partner, whether one may link to several, and whether there is an upper limit. State assumptions about unresolved rules. Use the domain's terms for relationship labels, such as `behandler` or `består av` in the Norwegian example.

<a id="notasjon-for-klassebokser-og-forbindelser"></a>
## Class boxes and relationship notation

An attribute may be `-tittel: String`; an operation may be `+endreTittel(nyTittel: String): void` or `+tellSeksjoner(): Integer`. Show `void` when the model or language uses it for no return value. Follow the task's convention for simplified class boxes.

| Visibility | Meaning |
| --- | --- |
| `+` | Public |
| `-` | Private to the class |
| `#` | Protected for the class and subclasses |
| `~` | Package visibility |

When modeling code, follow the language's actual rules or the stated design. In Python a leading underscore is a convention for internal use. Leave visibility unspecified if the task omits it.

| Relationship | Symbol and direction | Interpretation |
| --- | --- | --- |
| Generalization (inheritance) | Solid line with a hollow triangle at the superclass | An `Artikkel` is a `Kursressurs`. Multiplicity belongs on links between instances. |
| Association | Solid line, optionally named | A `Redaktør` follows up a `Kursressurs`. Show navigability only where relevant; still read multiplicity in both directions. |
| Aggregation (shared) | Hollow diamond at the whole | A `Samling` groups resources that may also exist independently. The diamond alone says little about how many collections a resource may belong to. |
| Composition | Filled diamond at the whole | A `Seksjon` has at most one owning collection at a time. Removing the collection also removes the sections it still owns. |

| Multiplicity | Number of objects at the end where the label appears |
| --- | --- |
| `0..1` | Zero or one |
| `1` | Exactly one |
| `2` | Exactly two; use the actual number needed |
| `*` or `0..*` | Zero or more |
| `1..*` | One or more |
| `2..5` | Two through five, inclusive |

<a id="generer-og-kontroller-diagrammet"></a>
## Generate and check the diagram

Use one model for all requested formats. For a typical class diagram, adapt the [JSON example of digital course collections](../assets/klassediagram.json). `attributes` uses `name`, `type` and `visibility`; `operations` uses `name`, `visibility`, `parameters` (name and type) and `returns`. Set `abstract: true` for abstract classes. `position: [x, y]` is optional for manual draw.io placement.

For `inheritance`, `from` is the subclass and `to` is the superclass. For `aggregation` and `composition`, `from` is the whole. `from_count` appears at `from` and `to_count` at `to`. Use strings such as `"0..8"` for counts. Leave unlabeled ends, types and visibility blank where the task does not specify them.

Run the [generator](../scripts/make_class_diagram.py) from the skill directory with Python 3.10 or later. Supply the required output file; without one, it validates the model.

```sh
python scripts/make_class_diagram.py assets/klassediagram.json
python scripts/make_class_diagram.py assets/klassediagram.json course.puml
python scripts/make_class_diagram.py assets/klassediagram.json course.mmd
python scripts/make_class_diagram.py assets/klassediagram.json course.drawio
```

Without Python, or if the diagram needs notation beyond the generator's fields, write editable UML source using the same rules. Use PlantUML for more precise UML notation or Mermaid for Markdown previews. See the [short PlantUML example](../assets/klassediagram.puml).

Check the model against the task even when JSON validation succeeds. Read relationships both ways; try zero at optional ends and the upper bound where finite. If aggregation versus composition matters, consider what happens on deleting the whole. Open the rendered diagram when possible to check that compartments, lines, symbols and numbers are readable. For an error in an existing diagram, show which symbol or end needs correction and what the corrected rule means.

<a id="lokal-eksport"></a>
## Local export

Run from the skill directory. The PlantUML renderer reads a self-contained `@startuml` block and selects the image format from the output extension. Supply the path to your PlantUML JAR. You can paste a `.mmd` file into a Markdown `mermaid` code block or use Mermaid CLI for local export.

```sh
python scripts/render_plantuml.py assets/klassediagram.puml class-diagram.svg --jar /path/to/plantuml.jar
mmdc -i assets/utkast-tilstand.mmd -o draft-state.svg
```

[Lucid Software class diagram video](https://www.youtube.com/watch?v=6XrL5jXmTwM) · [OMG UML 2.5.1](https://www.omg.org/spec/UML/2.5.1) · [PlantUML](https://plantuml.com/class-diagram) · [Mermaid](https://mermaid.js.org/syntax/classDiagram.html)
