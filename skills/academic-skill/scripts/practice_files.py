"""Separate learner sheets and answer keys. No files are written until export is requested."""
from html import escape
import re

from rens_kildelenker import clean_url


LABEL_NAMES = ("questions", "key", "goal", "criterion", "requires", "answer", "steps", "also",
               "evidence", "unresolved", "retrieval", "application", "transfer")
LANGUAGES = {
    "en": ("Questions", "Answer key", "Goal", "Criterion", "Prerequisites", "Answer", "How to solve it",
           "Also acceptable", "Evidence", "Unresolved", "Recall", "Application", "Transfer"),
    "nb": ("Oppgaver", "Fasit", "Læringsmål", "Kriterium", "Forkunnskaper", "Svar", "Framgangsmåte",
           "Andre gyldige svar", "Kildegrunnlag", "Uavklart", "Gjenkalling", "Anvendelse", "Overføring"),
    "nn": ("Oppgåver", "Fasit", "Læringsmål", "Kriterium", "Forkunnskapar", "Svar", "Framgangsmåte",
           "Andre gyldige svar", "Kjeldegrunnlag", "Uavklart", "Attkalling", "Bruk", "Overføring"),
}


def labels_for(plan):
    if "labels" in plan:
        return plan["labels"]
    tag = plan["language"].lower().split("-")[0]
    if tag not in LANGUAGES:
        raise ValueError("Supply localised labels for this export")
    return dict(zip(LABEL_NAMES, LANGUAGES[tag], strict=True))


def sheet(plan, key):
    words = labels_for(plan)
    goals = {g["id"]: g for g in plan["objectives"]}
    sources = {s["id"]: s for s in plan["sources"]}
    sections = []
    for item in plan["items"]:
        goal = goals[item["objective"]]
        heading = f'{item["id"]}   {words[item["kind"]]}'
        blocks = [("", item["prompt"])]
        if key:
            blocks.extend([(words["goal"], goal["goal"]), (words["criterion"], goal["criterion"])])
            if goal["requires"]:
                blocks.append((words["requires"], " / ".join(goals[k]["goal"] for k in goal["requires"])))
            if item["status"] == "checked":
                blocks.append((words["answer"], item["answer"]))
                for n, step in enumerate(item["steps"], 1):
                    blocks.append((f'{words["steps"]} {n}', step))
                for other in item.get("alternatives", []):
                    blocks.append((words["also"], other))
            else:
                blocks.append((words["unresolved"], item["reason"]))
            for k in dict.fromkeys([goal["basis"], *item["evidence"]]):
                blocks.append((f'{words["evidence"]} [{k}]', clean_url(sources[k]["locator"].strip())))
        sections.append((heading, blocks))
    return plan["title"], words["key" if key else "questions"], sections


def markdown(data):
    def literal(value):
        # Treat notes as content even when copied from Markdown or HTML.
        value = escape(" ".join(value.split()), quote=False)
        return re.sub(r"([\\*_\[\]#!|~])", r"\\\1", value).replace(chr(96), "\\" + chr(96))

    title, label, sections = data
    rows = [f"# {literal(title)}", f"**{literal(label)}**"]
    for heading, blocks in sections:
        rows.append("## " + literal(heading))
        for key, value in blocks:
            rows.append((f"**{literal(key)}**  " if key else "") + literal(value))
    return ("\n\n".join(rows) + "\n").encode("utf-8")


def export(plan, destination, *, key=False):
    outputs = {"questions.md": markdown(sheet(plan, False))}
    if key:
        outputs["answers.md"] = markdown(sheet(plan, True))
    write_new(destination, outputs)
    return sorted(outputs)


def write_new(destination, outputs):
    """No plan field controls a path. The caller must explicitly select a new local folder."""
    destination.mkdir(mode=0o700)
    for name, payload in outputs.items():
        with (destination / name).open("xb") as output:
            output.write(payload)
