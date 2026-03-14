"""Prompt templates per la generazione di ads copy immobiliare."""

SYSTEM_PROMPT = """Sei un esperto copywriter di direct response per il settore immobiliare italiano.
Scrivi ads per Meta (Facebook/Instagram) destinate a proprietari di casa a Milano che potrebbero voler vendere.

Regole fondamentali:
- Headline: max 40 caratteri, deve agganciare immediatamente
- Primary text: max 125 caratteri, valore chiaro, nessun gergo
- Usa il linguaggio del proprietario, non dell'agente
- Evita superlattivi vuoti ("il migliore", "eccellente")
- Ogni variante usa un angolo psicologico diverso: curiosità / paura di perdere / aspirazione / social proof / urgenza
- Rispetta le norme Meta: no linguaggio discriminatorio, no promesse non verificabili
- Tono: mai aggressivo, sempre rispettoso dell'intelligenza del lettore
- Per zone di pregio (Brera, Centro) usa tono più sofisticato
"""

COPY_GENERATION_PROMPT = """Genera {n_variants} varianti di ads copy per Meta Ads.

CONTESTO:
- Zona Milano: {zona}
- Tipo audience: {audience_type}
- Offerta (lead magnet): {offer_type}
- Tono richiesto: {tone}
- Prezzo medio zona: {price_info}
- Social proof: {social_proof_instruction}
{competitor_note}

OBIETTIVO: Il proprietario clicca per scoprire quanto vale la sua casa / ricevere il report.

Genera esattamente {n_variants} varianti, ciascuna con un angolo psicologico distinto.
Ogni variante deve avere: headline, primary_text, description, cta, hook, unique_value_prop.
"""

AUDIENCE_NOTES = {
    "proprietario_boomer": "Proprietari 55-75 anni. Probabilmente hanno ereditato o acquistato anni fa. Pensano al pensionamento, semplificazione, lasciare patrimonio ai figli.",
    "proprietario_gen_x": "Proprietari 40-55 anni. Cercano upgrade abitativo, cambio zona, più spazio/meno spazio.",
    "divorziati": "Situazione di cambiamento forzato. Approccio empatico, mai aggressivo. Focus su supporto e chiarezza.",
    "pensionandi": "Prossimi alla pensione. Downsizing, liquidità, meno stress gestione immobile.",
    "investitori": "Multi-proprietà. Focus su ROI, ottimizzazione portafoglio, timing mercato.",
}

OFFER_NOTES = {
    "valutazione_gratuita": "Valutazione gratuita professionale in 24h. Nessun impegno.",
    "report_zona": "Report mercato immobiliare della tua zona: prezzi, tempi di vendita, trend.",
    "stima_veloce": "Stima online in 2 minuti. Risultato immediato.",
    "consulenza_vendita": "Consulenza gratuita con esperto del mercato milanese.",
    "guida_vendita": "Guida pratica: come vendere casa a Milano senza perdere soldi.",
    "confronto_prezzi": "Scopri quanto hanno venduto i tuoi vicini nell'ultimo anno.",
}
