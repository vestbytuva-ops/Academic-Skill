"""Generated labels for academic slides and interval plots. Preserve supplied text."""

from typing import NamedTuple


class Labels(NamedTuple):
    references: str
    duration: str
    continued: str
    reference_value: str
    to: str
    decimal: str
    source: str = ""
    sources: str = ""

    def attribution(self, citations):
        # Existing nb/en plans supply complete citation lines without a generated prefix.
        prefix = self.source if len(citations) == 1 else self.sources
        return " · ".join([prefix, *citations] if prefix else citations)


LABELS = {
    "nb": Labels("Kilder", "Tid", "forts.", "Referanseverdi", "til", ","),
    "nn": Labels("Kjelder", "Tid", "framhald", "Referanseverdi", "til", ",", "Kjelde", "Kjelder"),
    "en": Labels("References", "Time", "continued", "Reference value", "to", "."),
    "de": Labels("Literaturverzeichnis", "Dauer", "Fortsetzung", "Referenzwert", "bis", ",", "Quelle", "Quellen"),
    "fr": Labels("Références", "Durée", "suite", "Valeur de référence", "à", ",", "Source", "Sources"),
    "es": Labels("Referencias", "Duración", "continuación", "Valor de referencia", "a", ",", "Fuente", "Fuentes"),
    "pt-BR": Labels("Referências", "Duração", "continuação", "Valor de referência", "a", ",", "Fonte", "Fontes"),
}
ALIASES = {"nb-NO": "nb", "nn-NO": "nn", "en-US": "en", "en-GB": "en", "de-DE": "de", "fr-FR": "fr", "es-ES": "es"}


def labels_for(language):
    if isinstance(language, str):
        primary = ALIASES.get(language, language)
        if primary in LABELS:
            return LABELS[primary]
    raise ValueError("Choose a language from " + ", ".join([*LABELS, *ALIASES]))
