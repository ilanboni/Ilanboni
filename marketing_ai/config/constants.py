"""
Costanti del dominio: zone Milano, tipi audience, tipi offerta, ecc.
"""
from enum import Enum


# ── Zone di Milano (municipalità + zone di pregio) ───────────────────────────
MILAN_ZONES = {
    "municipalita_1": ["Centro Storico", "Brera", "Moscova", "Porta Venezia"],
    "municipalita_2": ["Isola", "Stresa", "Niguarda", "Greco"],
    "municipalita_3": ["Città Studi", "Lambrate", "Ortica"],
    "municipalita_4": ["Vigentino", "Chiaravalle", "Nosedo", "Corvetto"],
    "municipalita_5": ["Tibaldi", "Ronchetto", "Gratosoglio"],
    "municipalita_6": ["Barona", "Lorenteggio", "Bande Nere"],
    "municipalita_7": ["Baggio", "Muggiano", "San Siro"],
    "municipalita_8": ["Quarto Oggiaro", "Vialba", "Affori"],
    "municipalita_9": ["Bicocca", "Turro", "Precotto"],
}

MILAN_PREMIUM_ZONES = [
    "Brera", "Centro Storico", "Porta Venezia", "Moscova",
    "Navigli", "Isola", "Città Studi", "Parioli"
]

# ── Tipi di proprietà ────────────────────────────────────────────────────────
class PropertyType(str, Enum):
    APPARTAMENTO = "appartamento"
    VILLA = "villa"
    ATTICO = "attico"
    BILOCALE = "bilocale"
    TRILOCALE = "trilocale"
    QUADRILOCALE = "quadrilocale"
    MONOLOCALE = "monolocale"
    CASA_INDIPENDENTE = "casa_indipendente"
    COMMERCIALE = "commerciale"

# ── Tipi di audience ─────────────────────────────────────────────────────────
class AudienceType(str, Enum):
    PROPRIETARIO_BOOMER = "proprietario_boomer"       # 55-75, proprietà ereditate/acquistate
    PROPRIETARIO_GEN_X = "proprietario_gen_x"         # 40-55, upgrade casa
    DIVORZIATI = "divorziati"                          # segnale vendita forte
    PENSIONANDI = "pensionandi"                        # downsizing
    INVESTITORI = "investitori"                        # multi-proprietà
    LOOKALIKE_VENDITORI = "lookalike_venditori"        # LAL dei lead convertiti
    RETARGETING_LANDING = "retargeting_landing"        # visitatori landing non convertiti

# ── Tipi di offerta (lead magnet) ────────────────────────────────────────────
class OfferType(str, Enum):
    VALUTAZIONE_GRATUITA = "valutazione_gratuita"
    REPORT_ZONA = "report_zona"
    STIMA_VELOCE = "stima_veloce"
    CONSULENZA_VENDITA = "consulenza_vendita"
    GUIDA_VENDITA = "guida_vendita"
    CONFRONTO_PREZZI = "confronto_prezzi"

# ── Obiettivi campagna Meta ──────────────────────────────────────────────────
class CampaignObjective(str, Enum):
    LEAD_GENERATION = "LEAD_GENERATION"
    CONVERSIONS = "CONVERSIONS"
    TRAFFIC = "TRAFFIC"
    REACH = "REACH"
    BRAND_AWARENESS = "BRAND_AWARENESS"

# ── Status campagna ──────────────────────────────────────────────────────────
class CampaignStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    DELETED = "DELETED"
    ARCHIVED = "ARCHIVED"

# ── Status lead ──────────────────────────────────────────────────────────────
class LeadStatus(str, Enum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    APPOINTMENT_SET = "appointment_set"
    VALUATION_DONE = "valuation_done"
    MANDATE_SIGNED = "mandate_signed"
    LOST = "lost"

# ── Segnali vendita imminente ────────────────────────────────────────────────
class SaleSignalType(str, Enum):
    CATASTO_IPOTECA = "catasto_ipoteca"
    SOCIAL_TRASLOCO = "social_trasloco"
    ANNUNCIO_AFFITTO_PRECEDENTE = "annuncio_affitto_precedente"
    CAMBIO_RESIDENZA = "cambio_residenza"
    SUCCESSIONE = "successione"
    DIVORZIO_SEGNALE = "divorzio_segnale"
    ISCRIZIONE_PORTALE_AFFITTI = "iscrizione_portale_affitti"

# ── Meta Ad placements ───────────────────────────────────────────────────────
META_PLACEMENTS = [
    "facebook_feed",
    "instagram_feed",
    "facebook_stories",
    "instagram_stories",
    "instagram_reels",
    "messenger_inbox",
]

# ── Formati creatività ───────────────────────────────────────────────────────
class CreativeFormat(str, Enum):
    SINGLE_IMAGE = "single_image"
    CAROUSEL = "carousel"
    VIDEO = "video"
    COLLECTION = "collection"

# ── Competitor keywords per Ad Library ──────────────────────────────────────
COMPETITOR_KEYWORDS = [
    "vendi casa Milano",
    "valutazione casa Milano",
    "agenzia immobiliare Milano",
    "comprare casa Milano",
    "mutuo casa Milano",
    "vendere appartamento",
    "valutazione gratuita immobile",
]
