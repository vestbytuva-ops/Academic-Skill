"""Generated report text and document language. Keep supplied labels unchanged."""

from typing import NamedTuple


class Labels(NamedTuple):
    tag: str
    source: str
    unit: str
    page: str
    summary_sheet: str
    data_sheet: str
    statistics: tuple[str, str, str, str]

    def caption(self, label, text):
        separator = "\u00a0: " if self.tag == "fr-FR" else ": "
        return label + separator + text

    def number(self, value):
        text = format(value, ".15g")
        return text if self.tag.startswith("en-") else text.replace(".", ",")


LABELS = {
    "nb": Labels("nb-NO", "Kilde", "Enhet", "Side", "Oversikt", "Data",
                 ("Serie", "Gjennomsnitt", "Laveste", "Høyeste")),
    "nn": Labels("nn-NO", "Kjelde", "Eining", "Side", "Oversikt", "Data",
                 ("Serie", "Gjennomsnitt", "Lågaste", "Høgaste")),
    "en": Labels("en-US", "Source", "Unit", "Page", "Summary", "Data",
                 ("Series", "Mean", "Minimum", "Maximum")),
    "de": Labels("de-DE", "Quelle", "Einheit", "Seite", "Übersicht", "Daten",
                 ("Datenreihe", "Mittelwert", "Minimum", "Maximum")),
    "fr": Labels("fr-FR", "Source", "Unité", "Page", "Synthèse", "Données",
                 ("Série", "Moyenne", "Minimum", "Maximum")),
    "es": Labels("es-ES", "Fuente", "Unidad", "Página", "Resumen", "Datos",
                 ("Serie", "Media", "Mínimo", "Máximo")),
    "pt-BR": Labels("pt-BR", "Fonte", "Unidade", "Página", "Resumo", "Dados",
                    ("Série", "Média", "Mínimo", "Máximo")),
}
LABELS["en-GB"] = LABELS["en"]._replace(tag="en-GB")
LABELS.update({labels.tag: labels for labels in LABELS.values()})


def labels_for(language):
    if not isinstance(language, str) or language not in LABELS:
        raise ValueError("language must be one of " + ", ".join(LABELS))
    return LABELS[language]
