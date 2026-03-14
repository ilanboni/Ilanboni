"""
Lead scoring basato su segnali di intent.
Score 0-100: maggiore = più pronto a vendere.
"""
from marketing_ai.core.models.lead import Lead


class LeadQualifier:
    """
    Regole di scoring deterministico.
    Ogni campo aggiunge o toglie punti.
    """

    TIMEFRAME_SCORES = {
        "immediato": 40,
        "3-6 mesi": 30,
        "6-12 mesi": 15,
        "solo curiosità": 5,
    }

    ZONA_BONUS = {
        "Brera": 10, "Centro Storico": 10, "Porta Venezia": 8,
        "Isola": 8, "Navigli": 7, "Città Studi": 7,
    }

    def score(self, lead: Lead) -> int:
        score = 0

        # Intenzione temporale (peso maggiore)
        score += self.TIMEFRAME_SCORES.get(lead.selling_timeframe or "", 0)

        # Ha fornito telefono (sempre vero se arriva qui)
        score += 20

        # Ha fornito email
        if lead.email:
            score += 10

        # Zona di pregio
        score += self.ZONA_BONUS.get(lead.property_zona or "", 5)

        # Tracciabilità campagna (lead più qualificato se tracciato)
        if lead.utm_campaign:
            score += 5

        # Cap a 100
        return min(score, 100)
