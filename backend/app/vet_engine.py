from dataclasses import dataclass, field
from typing import Protocol

from app.vet_symptoms import SYMPTOM_BY_ID

DISCLAIMER = (
    "To wskazówka pomocnicza, a nie diagnoza. Wirtualny weterynarz nie zastępuje wizyty "
    "u lekarza weterynarii."
)

ALERT_FINDINGS = {
    "weight_drop": "Alert zdrowotny: spadek wagi w ostatnich dniach.",
    "no_growth_young": "Alert zdrowotny: młody wąż nie przybiera na wadze.",
    "feeding_refusal": "Alert zdrowotny: długa odmowa jedzenia.",
}

SEVERITY_TEXT = {
    "see_vet": (
        "Zalecamy kontakt z lekarzem weterynarii zajmującym się gadami, najlepiej w ciągu "
        "najbliższych dni. Przy oddychaniu z otwartym pyskiem, krwawieniu lub zaburzeniach "
        "koordynacji nie zwlekaj."
    ),
    "improve_conditions": (
        "Najpierw sprawdź i popraw warunki w terrarium: temperatura (gradient cieplny), "
        "wilgotność, kryjówki i czystość. Obserwuj węża przez kilka dni. Jeśli objawy nie "
        "ustąpią lub się nasilą, skontaktuj się z lekarzem weterynarii."
    ),
    "observe": (
        "Na podstawie podanych informacji nie widać nic wyraźnie niepokojącego. Obserwuj węża "
        "i zapisuj ważenia, karmienia i wylinki w dzienniku. Jeśli coś się zmieni, powtórz "
        "konsultację lub skontaktuj się z lekarzem weterynarii."
    ),
}


@dataclass
class VetContext:
    snake_name: str
    species_name: str
    status: str
    symptoms: list[str]
    conditions_ok: bool | None
    duration_days: int | None
    weight_change_pct: float | None  # zmiana między dwoma ostatnimi ważeniami
    days_since_eaten: int | None
    alert_types: list[str] = field(default_factory=list)  # alerty z ostatnich 30 dni


@dataclass
class Assessment:
    severity: str
    recommendation: str
    findings: list[str]
    topics: list[str]


class VetAssessor(Protocol):
    def assess(self, ctx: VetContext) -> Assessment: ...


class RuleBasedAssessor:
    def assess(self, ctx: VetContext) -> Assessment:
        selected = [SYMPTOM_BY_ID[s] for s in ctx.symptoms]
        urgent = [s for s in selected if s["level"] == "urgent"]
        concerning = [s for s in selected if s["level"] == "concerning"]
        mild = [s for s in selected if s["level"] == "mild"]
        flags = [ALERT_FINDINGS[t] for t in ctx.alert_types if t in ALERT_FINDINGS]

        findings: list[str] = []
        topics: list[str] = []
        for s in urgent + concerning + mild:
            findings.append(f"Zgłoszony objaw: {s['label'].lower()}.")
            if s["topic"] not in topics:
                topics.append(s["topic"])
        findings += flags

        # dane z dziennika (informacyjnie)
        if ctx.weight_change_pct is not None:
            findings.append(
                f"Zmiana wagi między dwoma ostatnimi ważeniami: {ctx.weight_change_pct:+.1f}%."
            )
        if ctx.days_since_eaten is not None:
            findings.append(f"Ostatni zjedzony posiłek: {ctx.days_since_eaten} dni temu.")
        if ctx.status == "rest" and "refusing_food" in ctx.symptoms:
            findings.append("Wąż jest w okresie spoczynku, a wtedy odmowa jedzenia bywa normalna.")
        if "pre_shed" in ctx.symptoms:
            findings.append("Przed wylinką skóra matowieje, a oczy mleczne, to zwykle normalne.")
        if ctx.conditions_ok is False:
            findings.append("Warunki w terrarium nie spełniają zaleceń dla gatunku.")
            topics.append("husbandry")

        any_symptom = bool(urgent or concerning or mild)
        long_lasting = ctx.duration_days is not None and ctx.duration_days >= 14

        if urgent:
            severity = "see_vet"
        elif concerning and flags:
            severity = "see_vet"
        elif len(flags) >= 2 or len(concerning) + len(flags) >= 3:
            severity = "see_vet"
        elif long_lasting and any_symptom:
            severity = "see_vet"
            findings.append(f"Objawy trwają już {ctx.duration_days} dni.")
        elif ctx.conditions_ok is False or "retained_shed" in ctx.symptoms:
            severity = "improve_conditions"
            if "retained_shed" in ctx.symptoms and "humidity" not in topics:
                topics.append("humidity")
        else:
            severity = "observe"

        recommendation = f"{SEVERITY_TEXT[severity]}\n\n{DISCLAIMER}"
        return Assessment(severity, recommendation, findings, list(dict.fromkeys(topics)))


def get_assessor() -> VetAssessor:
    """Jedno miejsce do podmiany silnika (np. na model językowy)."""
    return RuleBasedAssessor()