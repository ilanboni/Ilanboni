"""
Definizione dettagliata dei segmenti di venditori.
Ogni segmento ha problema, desiderio, barriera, promessa, tono e CTA.
"""

SELLER_SEGMENTS = {
    "fast_seller": {
        "label": "Vende Veloce",
        "description": "Proprietario che ha urgenza di vendere entro 3-6 mesi",
        "problem": "Non so come vendere rapidamente senza perdere troppo valore",
        "desire": "Chiudere la vendita il prima possibile, anche accettando un prezzo leggermente inferiore",
        "barrier": "Paura di svendere | Non sa come trovare acquirenti veloci | Sfiducia nelle agenzie lente",
        "promise": "Vendiamo il tuo immobile in 60 giorni con acquirenti già pronti",
        "tone": "diretto, rassicurante, concreto",
        "cta": "Richiedi una valutazione urgente gratuita",
        "hooks": [
            "Devi vendere casa entro pochi mesi? Ecco come fare senza svendere.",
            "Acquirenti pronti a Milano: valutiamo il tuo immobile questa settimana.",
            "Vendi casa velocemente a Milano senza perdere valore.",
        ],
        "signals": ["immobile_sfitto", "separazione", "trasloco_lavoro", "liquidita"],
    },
    "max_price": {
        "label": "Massimizza Prezzo",
        "description": "Proprietario orientato ad ottenere il prezzo massimo di mercato",
        "problem": "Non conosco il valore reale del mio immobile, potrei vendere sotto prezzo",
        "desire": "Ottenere il massimo possibile, anche aspettando l'acquirente giusto",
        "barrier": "Incertezza sul prezzo | Non sa come negoziare | Paura di stimolare ribassi",
        "promise": "Analizziamo il mercato della tua zona e massimizziamo il prezzo di vendita",
        "tone": "analitico, autorevole, rassicurante",
        "cta": "Scopri quanto vale davvero il tuo immobile",
        "hooks": [
            "Molti proprietari a Milano stanno vendendo sotto prezzo senza saperlo.",
            "Conosci il vero valore del tuo appartamento nel tuo quartiere?",
            "Come vendere casa al prezzo più alto possibile a Milano.",
        ],
        "signals": ["annuncio_nuovo", "proprietario_informato", "zona_premium"],
    },
    "heir": {
        "label": "Erede",
        "description": "Ha ereditato un immobile e deve gestire la vendita",
        "problem": "Ho ereditato una casa e non so come gestire la vendita, soprattutto con altri eredi",
        "desire": "Vendere senza complicazioni legali o familiari, ottenere la propria parte",
        "barrier": "Complessità burocratica | Disaccordi tra eredi | Non sa il valore del bene",
        "promise": "Gestiamo tutto: dalla stima alla vendita, anche con più eredi coinvolti",
        "tone": "empatico, rassicurante, competente",
        "cta": "Parla con il nostro esperto in vendite ereditarie",
        "hooks": [
            "Hai ereditato un immobile a Milano? Ecco cosa fare.",
            "Vendere una casa ereditata a Milano: step by step.",
            "Gestisci la vendita dell'eredità senza stress.",
        ],
        "signals": ["eredita", "successione", "immobile_sfitto", "piu_eredi"],
    },
    "separation": {
        "label": "Separazione / Divorzio",
        "description": "Coppia in separazione che deve vendere l'immobile coniugale",
        "problem": "Dobbiamo vendere la casa ma la situazione è complicata tra noi",
        "desire": "Vendere in tempi ragionevoli, dividere equamente il ricavato",
        "barrier": "Conflitti tra le parti | Non si accordano sul prezzo | Blocco emotivo",
        "promise": "Gestiamo vendite delicate con discrezione e professionalità",
        "tone": "empatico, discreto, professionale",
        "cta": "Richiedi una consulenza riservata",
        "hooks": [
            "Vendere casa durante una separazione: come tutelare i tuoi interessi.",
            "Separazione e immobile condiviso: guida pratica per vendere serenamente.",
        ],
        "signals": ["separazione", "divorzio", "immobile_coniugale"],
    },
    "vacant_property": {
        "label": "Immobile Sfitto",
        "description": "Proprietario con casa vuota non utilizzata",
        "problem": "La casa è vuota, pago spese e tasse senza ricavare nulla",
        "desire": "Liberarsi del peso economico dell'immobile vuoto",
        "barrier": "Attaccamento emotivo | Crede valga meno | Non sa come trovar compratori",
        "promise": "Trasformiamo il tuo immobile sfitto in liquidità reale",
        "tone": "pratico, economico, orientato al beneficio concreto",
        "cta": "Calcola quanto stai perdendo ogni mese",
        "hooks": [
            "Hai una casa vuota a Milano? Ogni mese perdi soldi.",
            "Quanto ti costa tenere un immobile sfitto a Milano?",
            "Stop alle spese inutili: vendi il tuo immobile vuoto al prezzo giusto.",
        ],
        "signals": ["immobile_sfitto", "utenze_basse", "nessun_affittuario"],
    },
    "old_listing": {
        "label": "Annuncio Vecchio / Invenduto",
        "description": "Ha già provato a vendere ma l'immobile è ancora sul mercato",
        "problem": "La mia casa è sul mercato da mesi e non vendo",
        "desire": "Capire perché non vende e trovare la soluzione giusta",
        "barrier": "Frustrazione accumulata | Sfiducia | Potrebbe aver perso valore",
        "promise": "Analizziamo gratuitamente perché non hai ancora venduto e ti diciamo come risolvere",
        "tone": "empatico, problem-solver, diretto",
        "cta": "Scopri perché la tua casa non vende",
        "hooks": [
            "Se la tua casa è sul mercato da mesi, il problema potrebbe non essere il prezzo.",
            "Perché la tua casa non vende ancora? Analisi gratuita.",
            "Immobile invenduto da mesi: ecco le vere cause e come rimediare.",
        ],
        "signals": ["annuncio_vecchio", "prezzo_ribassato_piu_volte", "cambiamento_agenzia"],
    },
    "failed_sale": {
        "label": "Vendita Fallita",
        "description": "Ha già tentato di vendere senza successo",
        "problem": "Ho già provato con un'altra agenzia ma non ho venduto",
        "desire": "Trovare finalmente il compratore giusto",
        "barrier": "Sfiducia nelle agenzie | Frustrazione | Abbassamento aspettative",
        "promise": "Approcciamo diversamente: analisi reale, strategia su misura",
        "tone": "onesto, diretto, competente",
        "cta": "Racconta la tua situazione, analizziamo gratuitamente",
        "hooks": [
            "Hai già provato a vendere senza successo? Ecco cosa è andato storto.",
            "Perché molti proprietari cambiano agenzia a Milano.",
        ],
        "signals": ["agenzia_multipla", "annuncio_vecchio", "frustrazione"],
    },
    "renovation": {
        "label": "Immobile da Ristrutturare",
        "description": "Ha un immobile in cattive condizioni che non sa come valorizzare",
        "problem": "La casa ha bisogno di lavori: non so se ristrutturare o vendere così com'è",
        "desire": "Non spendere soldi in ristrutturazione e vendere comunque a buon prezzo",
        "barrier": "Non conosce il mercato dei ristrutturatori | Paura di svendere",
        "promise": "Troviamo compratori specializzati in immobili da ristrutturare: nessuna spesa anticipata",
        "tone": "pratico, rassicurante, orientato al beneficio",
        "cta": "Valutazione gratuita: vendi com'è senza ristrutturare",
        "hooks": [
            "Hai una casa da ristrutturare? Compratori specializzati la cercano a Milano.",
            "Vendi il tuo immobile da ristrutturare senza spendere nulla.",
        ],
        "signals": ["immobile_datato", "annuncio_con_lavori_necessari", "prezzo_basso"],
    },
    "investor": {
        "label": "Investitore Immobiliare",
        "description": "Proprietario con portfolio immobiliare che vuole dismettere asset",
        "problem": "Voglio ottimizzare il mio portafoglio: alcuni asset non performano come previsto",
        "desire": "Massimizzare il ritorno sull'investimento al momento della vendita",
        "barrier": "Complessità fiscale | Trova il momento giusto per vendere",
        "promise": "Analisi ROI e timing ottimale per dismettere i tuoi asset immobiliari",
        "tone": "professionale, analitico, orientato ai numeri",
        "cta": "Analisi gratuita del tuo portafoglio immobiliare",
        "hooks": [
            "Il tuo immobile a reddito sta rendendo abbastanza?",
            "Quando è il momento giusto per dismettere un asset immobiliare a Milano.",
            "Investitori: confronta il rendimento del tuo immobile con il mercato.",
        ],
        "signals": ["bassa_resa", "immobile_a_reddito", "portfolio_multiplo"],
    },
    "dissatisfied": {
        "label": "Insoddisfatto dell'Attuale Agenzia",
        "description": "Sta lavorando con un'agenzia ma non è soddisfatto dei risultati",
        "problem": "La mia agenzia non sta ottenendo risultati: poche visite, nessuna offerta",
        "desire": "Trovare un'agenzia che si impegni davvero e porti risultati concreti",
        "barrier": "Vincolato da contratto | Paura di peggiorare | Non sa come cambiare",
        "promise": "Ti mostriamo cosa faremmo diversamente: confronto gratuito e onesto",
        "tone": "diretto, competente, rispettoso",
        "cta": "Confronta il nostro approccio senza impegno",
        "hooks": [
            "La tua agenzia non sta vendendo la tua casa? Ecco perché.",
            "Poche visite, nessuna offerta: quando è ora di cambiare agenzia.",
        ],
        "signals": ["cambiamento_agenzia", "annuncio_vecchio", "frustrazione"],
    },
}


def get_segment_info(segment_key: str) -> dict:
    return SELLER_SEGMENTS.get(segment_key, {})


def get_hooks_for_segment(segment_key: str) -> list[str]:
    return SELLER_SEGMENTS.get(segment_key, {}).get("hooks", [])


def get_all_segment_keys() -> list[str]:
    return list(SELLER_SEGMENTS.keys())
