"""
Quartieri e macro-zone di Milano.
Usati per targeting, generazione copy e landing dedicate.
"""

MILAN_ZONES = {
    "Centro Storico": {
        "macro": "Centro",
        "tier": "premium",
        "avg_price_sqm": 9500,
        "keywords": ["centro storico", "Duomo", "Scala", "quadrilatero"],
        "buyer_profile": "alto profilo, investitori, professionisti",
        "seller_profile": "investitori, proprietari di lungo periodo",
        "tone": "esclusivo, raffinato",
    },
    "Brera": {
        "macro": "Centro",
        "tier": "premium",
        "avg_price_sqm": 9200,
        "keywords": ["Brera", "pinacoteca", "via Fiori Chiari", "design"],
        "buyer_profile": "artisti, professionisti creativi, benestanti",
        "seller_profile": "proprietari storici, investitori",
        "tone": "artistico, raffinato",
    },
    "Porta Venezia": {
        "macro": "Centro-Est",
        "tier": "alto",
        "avg_price_sqm": 7500,
        "keywords": ["Porta Venezia", "corso Buenos Aires", "giardini"],
        "buyer_profile": "giovani professionisti, coppie, internazionali",
        "seller_profile": "proprietari storici, eredi",
        "tone": "vivace, contemporaneo",
    },
    "Porta Romana": {
        "macro": "Centro-Sud",
        "tier": "alto",
        "avg_price_sqm": 7200,
        "keywords": ["Porta Romana", "Bocconi", "universitario"],
        "buyer_profile": "professionisti, famiglie, investitori studentati",
        "seller_profile": "proprietari storici",
        "tone": "elegante, consolidato",
    },
    "Porta Nuova": {
        "macro": "Centro-Nord",
        "tier": "premium",
        "avg_price_sqm": 10000,
        "keywords": ["Porta Nuova", "Varesine", "Bosco Verticale", "nuovi uffici"],
        "buyer_profile": "manager, internazionali, investitori",
        "seller_profile": "investitori, early buyer del nuovo sviluppo",
        "tone": "moderno, smart, internazionale",
    },
    "Isola": {
        "macro": "Nord",
        "tier": "medio-alto",
        "avg_price_sqm": 6800,
        "keywords": ["Isola", "social district", "giovani", "street art"],
        "buyer_profile": "giovani professionisti, creativi",
        "seller_profile": "proprietari storici, eredi del quartiere operaio",
        "tone": "autentico, di tendenza",
    },
    "Garibaldi": {
        "macro": "Nord",
        "tier": "alto",
        "avg_price_sqm": 8500,
        "keywords": ["Garibaldi", "corso Como", "lifestyle", "nightlife"],
        "buyer_profile": "giovani professionisti, investitori AirBnB",
        "seller_profile": "investitori, proprietari store",
        "tone": "trendy, energico",
    },
    "Navigli": {
        "macro": "Sud-Ovest",
        "tier": "medio-alto",
        "avg_price_sqm": 6500,
        "keywords": ["Navigli", "Darsena", "aperitivo", "canale"],
        "buyer_profile": "giovani, creativi, turisti/affitti brevi",
        "seller_profile": "proprietari storici del quartiere popolare",
        "tone": "informale, vitale",
    },
    "CityLife": {
        "macro": "Ovest",
        "tier": "premium",
        "avg_price_sqm": 9800,
        "keywords": ["CityLife", "torri", "mall", "moderno"],
        "buyer_profile": "alto profilo, famiglie benestanti",
        "seller_profile": "early buyer del nuovo distretto",
        "tone": "moderno, lusso accessibile",
    },
    "Città Studi": {
        "macro": "Est",
        "tier": "medio",
        "avg_price_sqm": 5500,
        "keywords": ["Città Studi", "Politecnico", "universitario", "studenti"],
        "buyer_profile": "studenti, giovani coppie, investitori",
        "seller_profile": "proprietari di lungo periodo",
        "tone": "pratico, diretto",
    },
    "Lambrate": {
        "macro": "Est",
        "tier": "medio",
        "avg_price_sqm": 5200,
        "keywords": ["Lambrate", "design district", "ex-industriale"],
        "buyer_profile": "giovani creativi, professionisti",
        "seller_profile": "proprietari operai, eredi",
        "tone": "emergente, autentico",
    },
    "Bicocca": {
        "macro": "Nord-Est",
        "tier": "medio",
        "avg_price_sqm": 4800,
        "keywords": ["Bicocca", "università", "campus", "ricerca"],
        "buyer_profile": "universitari, ricercatori, famiglie",
        "seller_profile": "investitori studentati",
        "tone": "moderno, pratico",
    },
    "San Siro": {
        "macro": "Ovest",
        "tier": "medio",
        "avg_price_sqm": 5000,
        "keywords": ["San Siro", "stadio", "quartiere residenziale"],
        "buyer_profile": "famiglie, tifosi, lavoratori",
        "seller_segment": "proprietari storici",
        "tone": "popolare, diretto",
    },
    "Fiera": {
        "macro": "Ovest",
        "tier": "medio-alto",
        "avg_price_sqm": 5800,
        "keywords": ["Fiera", "Sempione", "esposizioni"],
        "buyer_profile": "professionisti, famiglie",
        "seller_profile": "proprietari di lungo periodo",
        "tone": "solido, borghese",
    },
    "Zona Certosa": {
        "macro": "Nord-Ovest",
        "tier": "medio",
        "avg_price_sqm": 4500,
        "keywords": ["Certosa", "Quarto Oggiaro", "zona nord"],
        "buyer_profile": "famiglie, lavoratori",
        "seller_profile": "proprietari storici",
        "tone": "diretto, pratico",
    },
    "Lorenteggio": {
        "macro": "Sud-Ovest",
        "tier": "medio-basso",
        "avg_price_sqm": 4000,
        "keywords": ["Lorenteggio", "Giambellino", "zona sud"],
        "buyer_profile": "famiglie, primo acquisto",
        "seller_profile": "proprietari storici, eredi",
        "tone": "diretto, rassicurante",
    },
    "Barona": {
        "macro": "Sud",
        "tier": "medio",
        "avg_price_sqm": 4200,
        "keywords": ["Barona", "ex-industriale", "riqualificazione"],
        "buyer_profile": "giovani coppie, primo acquisto",
        "seller_profile": "proprietari operai, eredi",
        "tone": "emergente, autentico",
    },
    "Corvetto": {
        "macro": "Sud-Est",
        "tier": "medio",
        "avg_price_sqm": 4100,
        "keywords": ["Corvetto", "Vigentino", "residenziale"],
        "buyer_profile": "famiglie, lavoratori",
        "seller_profile": "proprietari storici",
        "tone": "diretto, pratico",
    },
    "Nolo": {
        "macro": "Nord-Est",
        "tier": "medio-alto",
        "avg_price_sqm": 5700,
        "keywords": ["NoLo", "North of Loreto", "trendy", "emergente"],
        "buyer_profile": "giovani professionisti, creativi",
        "seller_profile": "proprietari storici che colgono rivalutazione",
        "tone": "hipster, diretto",
    },
}

MACRO_ZONES = {
    "Centro": ["Centro Storico", "Brera"],
    "Centro-Est": ["Porta Venezia"],
    "Centro-Sud": ["Porta Romana"],
    "Centro-Nord": ["Porta Nuova", "Garibaldi"],
    "Nord": ["Isola", "Bicocca", "Zona Certosa"],
    "Nord-Est": ["Lambrate", "Nolo"],
    "Nord-Ovest": ["Zona Certosa"],
    "Est": ["Città Studi", "Lambrate"],
    "Ovest": ["San Siro", "Fiera", "CityLife"],
    "Sud": ["Barona", "Lorenteggio"],
    "Sud-Est": ["Corvetto"],
    "Sud-Ovest": ["Navigli", "Lorenteggio"],
}

TIER_ORDER = ["premium", "alto", "medio-alto", "medio", "medio-basso"]


def get_zone_info(quartiere: str) -> dict:
    return MILAN_ZONES.get(quartiere, {})


def get_zones_by_tier(tier: str) -> list[str]:
    return [z for z, info in MILAN_ZONES.items() if info.get("tier") == tier]


def get_zones_by_macro(macro: str) -> list[str]:
    return MACRO_ZONES.get(macro, [])
