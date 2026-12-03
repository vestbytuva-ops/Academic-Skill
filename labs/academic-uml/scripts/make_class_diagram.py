"""Validate a UML class model and export editable PlantUML, Mermaid or draw.io."""

import argparse
import json
import re
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from xml.etree import ElementTree as ET


MULTIPLICITY = re.compile(r"(?:\*|[0-9]+(?:\.\.(?:[0-9]+|\*))?)")
DATA_TYPE = re.compile(r"[^\W\d][\w.\[\], ?|]*")
RELATION_ARROW = {
    "inheritance": "--|>",
    "association": "--",
    "aggregation": "o--",
    "composition": "*--",
}
HEADER_HEIGHT = 34
MEMBER_HEIGHT = 25


@dataclass(frozen=True)
class Class:
    name: str
    abstract: bool
    attributes: list[str]
    operations: list[tuple[str, str]]
    position: list[int] | None


@dataclass(frozen=True)
class Relation:
    kind: str
    source: str
    target: str
    source_count: str
    target_count: str
    label: str


def fields(value, context, *allowed):
    if not isinstance(value, dict):
        raise ValueError(f"{context}: forventet et JSON-objekt.")
    unknown = value.keys() - set(allowed)
    if unknown:
        raise ValueError(f"{context}: ukjent felt {', '.join(sorted(unknown))}.")
    return value


def records(record, key, context):
    value = record.get(key, [])
    if not isinstance(value, list):
        raise ValueError(f"{context}: {key} må være en liste.")
    return value


def identifier(value, context):
    if not isinstance(value, str) or not value.isidentifier():
        raise ValueError(f"{context}: bruk et gyldig navn med bokstaver, sifre eller understrek.")
    return value


def visibility(value, context):
    if value not in ("", "+", "-", "#", "~"):
        raise ValueError(f"{context}: visibility må være +, -, #, ~ eller tom.")
    return value


def data_type(value, context):
    if not isinstance(value, str) or (value and not DATA_TYPE.fullmatch(value)):
        raise ValueError(f"{context}: skriv et typenavn, for eksempel String, int eller list[Bok].")
    return value.strip()


def typed_name(entry, context):
    name = identifier(entry.get("name"), context)
    kind = data_type(entry.get("type", ""), context)
    return name, kind


def read_parameters(values, context):
    entries = {}
    for value in values:
        name, kind = typed_name(fields(value, context, "name", "type"), context)
        if name in entries:
            raise ValueError(f"{context}: parameteren {name!r} er oppgitt flere ganger.")
        entries[name] = kind
    return entries


def with_type(name, kind, separator=": "):
    return f"{name}{separator}{kind}" if kind else name


def parse_class(raw, number):
    context = f"Klasse {number}"
    entry = fields(raw, context, "name", "abstract", "attributes", "operations", "position")
    name = identifier(entry.get("name"), context)
    abstract = entry.get("abstract", False)
    if not isinstance(abstract, bool):
        raise ValueError(f"{name}: abstract må være true eller false.")
    position = entry.get("position")
    if position is not None and (not isinstance(position, list) or len(position) != 2
                                 or any(type(coord) is not int or coord < 0 for coord in position)):
        raise ValueError(f"{name}: position må være [x, y] med to ikke-negative heltall.")

    attributes = {}
    for raw_attribute in records(entry, "attributes", name):
        item = fields(raw_attribute, name, "name", "type", "visibility")
        attr, kind = typed_name(item, name)
        if attr in attributes:
            raise ValueError(f"{name}: attributtet {attr!r} er oppgitt flere ganger.")
        prefix = visibility(item.get("visibility", ""), f"{name}.{attr}")
        attributes[attr] = with_type(prefix + attr, kind)

    operations = {}
    for raw_operation in records(entry, "operations", name):
        item = fields(raw_operation, name, "name", "parameters", "returns", "visibility")
        operation = identifier(item.get("name"), name)
        context = f"{name}.{operation}"
        parameters = read_parameters(records(item, "parameters", context), context)
        overload = (operation, tuple(parameters.values()))
        if overload in operations:
            raise ValueError(f"{context}: denne operasjonen er oppgitt flere ganger.")
        prefix = visibility(item.get("visibility", ""), context)
        arguments = ", ".join(with_type(param, kind) for param, kind in parameters.items())
        operations[overload] = f"{prefix}{operation}({arguments})", data_type(item.get("returns", ""), context)
    return Class(name, abstract, list(attributes.values()), list(operations.values()), position)


def multiplicity(value, context):
    if not isinstance(value, str) or (value and not MULTIPLICITY.fullmatch(value)):
        raise ValueError(f"{context}: bruk et antall som 1, 0..1, *, 1..* eller 2..5.")
    if ".." in value:
        lower, upper = value.split("..")
        if upper != "*" and int(lower) > int(upper):
            raise ValueError(f"{context}: nedre grense er større enn øvre grense.")
    return value


def read_label(value, context, *, required=False):
    if (not isinstance(value, str) or (required and not value.strip())
            or any(ord(char) < 32 or char in '<>{}"' for char in value) or len(value.splitlines()) > 1):
        raise ValueError(f"{context}: bruk vanlig tekst på én linje.")
    return value.strip()


def parse_relation(raw, number, classes):
    context = f"Relasjon {number}"
    entry = fields(raw, context, "kind", "from", "to", "from_count", "to_count", "label")
    kind = entry.get("kind")
    if not isinstance(kind, str) or kind not in RELATION_ARROW:
        raise ValueError(f"{context}: velg inheritance, association, aggregation eller composition.")
    source = identifier(entry.get("from"), f"{context}, from")
    target = identifier(entry.get("to"), f"{context}, to")
    if source not in classes or target not in classes:
        raise ValueError(f"{context}: {source!r} og {target!r} må vise til registrerte klasser.")
    source_count = multiplicity(entry.get("from_count", ""), f"{context} ved {source}")
    target_count = multiplicity(entry.get("to_count", ""), f"{context} ved {target}")
    if kind == "inheritance" and (source_count or target_count):
        raise ValueError(f"{context}: arv har ingen multiplisitet.")
    if kind == "composition" and source_count:
        upper = source_count.split("..")[-1]
        if upper == "*" or int(upper) > 1:
            raise ValueError(f"{context}: multiplisiteten ved helheten {source!r} kan være høyst 1.")
    label = read_label(entry.get("label", ""), f"{context}, label")
    return Relation(kind, source, target, source_count, target_count, label)


def parse_model(raw):
    model = fields(raw, "Modell", "title", "classes", "relations")
    title = read_label(model.get("title", "Klassediagram"), "Tittel", required=True)
    classes = {}
    for index, raw_class in enumerate(records(model, "classes", "Modell"), start=1):
        item = parse_class(raw_class, index)
        if item.name in classes:
            raise ValueError(f"Klassen {item.name!r} er oppgitt flere ganger.")
        classes[item.name] = item
    if not classes:
        raise ValueError("Modellen trenger minst én klasse.")
    relations = [parse_relation(value, index, classes)
                 for index, value in enumerate(records(model, "relations", "Modell"), start=1)]
    inheritance = TopologicalSorter()
    for relation in relations:
        if relation.kind == "inheritance":
            inheritance.add(relation.source, relation.target)
    try:
        inheritance.prepare()
    except CycleError as exc:
        raise ValueError(f"Arv danner en sirkel mellom {' → '.join(exc.args[1])}.") from exc
    return title, list(classes.values()), relations


def render_text(classes, relations, aliases, *, mermaid):
    lines = ["classDiagram", "direction LR"] if mermaid else ["@startuml", "skinparam classAttributeIconSize 0"]
    for item in classes:
        alias = aliases[item.name]
        if mermaid:
            lines.append(f'class {alias}["{item.name}"] {{')
            if item.abstract:
                lines.append("  <<abstract>>")
            lines.extend("  " + attr for attr in item.attributes)
            lines.extend("  " + with_type(signature, result, " ")
                         for signature, result in item.operations)
            lines.append("}")
        else:
            kind = "abstract class" if item.abstract else "class"
            lines.append(f'{kind} "{item.name}" as {alias} {{')
            lines.extend("  " + attr for attr in item.attributes)
            lines.extend("  " + with_type(signature, result) for signature, result in item.operations)
            lines.append("}")
    for relation in relations:
        if mermaid and relation.kind == "inheritance":
            label = f" : {relation.label}" if relation.label else ""
            lines.append(f"{aliases[relation.target]} <|-- {aliases[relation.source]}{label}")
            continue
        tokens = [aliases[relation.source]]
        if relation.source_count:
            tokens.append(f'"{relation.source_count}"')
        tokens.append(RELATION_ARROW[relation.kind])
        if relation.target_count:
            tokens.append(f'"{relation.target_count}"')
        tokens.append(aliases[relation.target])
        if relation.label:
            tokens.extend((":", relation.label))
        lines.append(" ".join(tokens))
    if not mermaid:
        lines.append("@enduml")
    return ("\n".join(lines) + "\n").encode("utf-8")


def drawio_vertex(root, cell_id, parent, label, style, box, *, child=False):
    cell = ET.SubElement(root, "mxCell", id=cell_id, parent=parent, value=label, vertex="1", style=style)
    if child:
        cell.set("connectable", "0")
    geometry = dict(zip(("x", "y", "width", "height"), map(str, box)))
    ET.SubElement(cell, "mxGeometry", geometry, **{"as": "geometry"})


def drawio_class(root, item, alias, x, y, width, attributes, operations):
    operation_top = HEADER_HEIGHT + MEMBER_HEIGHT * max(1, len(attributes))
    height = operation_top + MEMBER_HEIGHT * max(1, len(operations))
    style = (f"swimlane;html=0;horizontal=1;startSize={HEADER_HEIGHT};swimlaneLine=1;collapsible=0;container=1;"
             "rounded=0;fillColor=#e8f0fb;swimlaneFillColor=#ffffff;strokeColor=#335d91;"
             "fontColor=#172b3a;fontSize=16;whiteSpace=wrap;fontStyle=")
    drawio_vertex(root, alias, "1", item.name, style + ("3" if item.abstract else "1"), (x, y, width, height))
    text_style = ("text;html=0;align=left;verticalAlign=middle;spacingLeft=8;spacingRight=8;"
                  "fontColor=#172b3a;fontSize=14;whiteSpace=wrap;resizable=0;movable=0;")
    for tag, compartment, top in (("attribute", attributes, HEADER_HEIGHT),
                                   ("operation", operations, operation_top)):
        for index, label in enumerate(compartment):
            drawio_vertex(root, f"{alias}-{tag}-{index}", alias, label, text_style,
                          (0, top + index * MEMBER_HEIGHT, width, MEMBER_HEIGHT), child=True)
    drawio_vertex(root, f"{alias}-divider", alias, "",
                  "shape=line;strokeColor=#335d91;resizable=0;movable=0;",
                  (0, operation_top, width, 1), child=True)


def drawio_relation(root, relation, aliases, index):
    marker = {
        "inheritance": "startArrow=none;endArrow=block;endFill=0;",
        "association": "startArrow=none;endArrow=none;",
        "aggregation": "startArrow=diamond;startFill=0;endArrow=none;",
        "composition": "startArrow=diamond;startFill=1;endArrow=none;",
    }[relation.kind]
    common = "edgeStyle=orthogonalEdgeStyle;html=0;strokeColor=#355268;strokeWidth=1.5;fontSize=14;"
    edge_id = f"relation-{index}"
    cell = ET.SubElement(root, "mxCell", id=edge_id, parent="1", value=relation.label, edge="1",
                         source=aliases[relation.source], target=aliases[relation.target],
                         style=common + marker)
    ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
    for end, count, relative in (("from", relation.source_count, "-0.82"), ("to", relation.target_count, "0.82")):
        if count:
            label = ET.SubElement(root, "mxCell", id=f"{edge_id}-{end}", parent=edge_id,
                                  value=count, vertex="1", connectable="0",
                                  style="edgeLabel;html=0;align=center;verticalAlign=middle;fontSize=14;")
            geometry = ET.SubElement(label, "mxGeometry", x=relative, y="16", relative="1", **{"as": "geometry"})
            ET.SubElement(geometry, "mxPoint", **{"as": "offset"})


def render_drawio(title, classes, relations, aliases):
    diagram = ET.Element("mxfile", compressed="false")
    page = ET.SubElement(diagram, "diagram", id="page-1", name=title)
    graph = ET.SubElement(page, "mxGraphModel", grid="1", gridSize="10")
    root = ET.SubElement(graph, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")
    members = {item.name: (item.attributes, [with_type(*operation) for operation in item.operations])
               for item in classes}
    widths = {name: max(190, max(map(len, (name, *attrs, *ops))) * 8 + 24)
              for name, (attrs, ops) in members.items()}
    column_width = max(widths.values()) + 140
    rows = max(max(1, len(attrs)) + max(1, len(ops)) for attrs, ops in members.values())
    columns = min(3, len(classes))
    for index, item in enumerate(classes):
        row, column = divmod(index, columns)
        x, y = item.position or (40 + column * column_width, 40 + row * (160 + rows * MEMBER_HEIGHT))
        drawio_class(root, item, aliases[item.name], x, y, widths[item.name], *members[item.name])
    for index, relation in enumerate(relations, start=1):
        drawio_relation(root, relation, aliases, index)
    ET.indent(diagram)
    encoded = ET.tostring(diagram, encoding="utf-8", xml_declaration=True)
    ET.fromstring(encoded)
    return encoded + b"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path, nargs="?", help=".puml, .mmd eller .drawio. Utelat for å sjekke modellen.")
    args = parser.parse_args()
    try:
        title, classes, relations = parse_model(json.loads(args.model.read_text(encoding="utf-8-sig")))
        if args.output is None:
            print(f"BESTÅTT: {len(classes)} klasser og {len(relations)} relasjoner.")
            return
        aliases = {item.name: f"UML_C{index}" for index, item in enumerate(classes, start=1)}
        suffix = args.output.suffix.lower()
        if suffix == ".drawio":
            content = render_drawio(title, classes, relations, aliases)
        elif suffix in {".puml", ".mmd"}:
            content = render_text(classes, relations, aliases, mermaid=(suffix == ".mmd"))
        else:
            parser.error("Utfilen må ha endelsen .puml, .mmd eller .drawio.")
        with args.output.open("xb") as output:
            output.write(content)
    except (OSError, ValueError, ET.ParseError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
