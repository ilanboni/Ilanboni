# Growth Marketing System – Milano Real Estate

Sistema semi-autonomo di growth marketing per agenzia immobiliare a Milano.
Genera lead di proprietari che vogliono vendere casa, ottimizza campagne e landing automaticamente.

---

## Architettura

```
growth-system/
├── api/                     # FastAPI – endpoint REST
│   └── routes/              # leads, campaigns, landing, analytics, decisions, signals, competitors, experiments, reports
├── config/                  # Impostazioni, quartieri, segmenti venditori
├── database/                # SQLAlchemy models + connessione
├── modules/                 # Moduli principali (uno per funzionalità)
│   ├── ads_copy_generator/      # Genera copy Meta Ads con Claude AI
│   ├── creative_brief_generator/ # Brief creativi per designer e videomaker
│   ├── audience_manager/        # Gestione pubblici Meta
│   ├── landing_generator/       # Landing page HTML complete
│   ├── landing_optimizer/       # A/B test e ottimizzazione landing
│   ├── offer_generator/         # Offerte e lead magnet
│   ├── imminent_sale_signal_analyzer/ # Segnali di vendita imminente
│   ├── competitor_ad_analyzer/  # Analisi Meta Ad Library
│   ├── analytics_collector/     # Raccolta metriche + diagnosi
│   ├── experiment_manager/      # Gestione A/B test
│   ├── decision_engine/         # Regole di ottimizzazione automatica
│   ├── lead_manager/            # Lifecycle lead + CRM sync
│   ├── campaign_generator/      # Generazione campagne complete
│   ├── scheduler/               # Job automatici APScheduler
│   └── reporting/               # Report e dashboard
├── templates/
│   └── landing/             # Template HTML Jinja2 per landing
└── utils/                   # Logger strutturato + audit trail
```

---

## Stack Tecnologico

| Layer | Tecnologia | Motivazione |
|-------|-----------|-------------|
| Backend | Python + FastAPI | Veloce, asincrono, ottimo ecosistema AI/ML |
| Database | PostgreSQL + SQLAlchemy | ACID, JSON columns, query complesse |
| AI/Copy | Anthropic Claude | Generazione copy italiano di qualità |
| Scheduler | APScheduler | Job in-process senza infrastruttura extra |
| Landing | Jinja2 → Replit | Template flessibili, deploy semplice |
| Meta API | facebook-business SDK | Integrazione ufficiale Meta Ads |
| HTTP | httpx | Client asincrono per API esterne |
| Logging | structlog | Log JSON strutturati, production-ready |

---

## Setup

### 1. Prerequisiti
```bash
Python 3.11+
PostgreSQL 14+
```

### 2. Installazione
```bash
cd growth-system
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configurazione
```bash
cp .env.example .env
# Edita .env con i tuoi valori:
# - DATABASE_URL (PostgreSQL)
# - ANTHROPIC_API_KEY (Claude AI)
# - META_ACCESS_TOKEN + META_AD_ACCOUNT_ID (opzionale per start)
# - REPLIT_API_TOKEN (opzionale per start)
```

### 4. Database
```bash
python -c "from database.connection import init_db; init_db()"
```

### 5. Avvio
```bash
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

API docs disponibili su: `http://localhost:8000/docs`

---

## Modalità Operative

### SUGGEST Mode (default)
Il sistema analizza dati e propone azioni. L'operatore approva prima di applicare.

```bash
# In .env:
OPERATION_MODE=suggest
```

Flusso:
1. Il sistema rileva un problema (es: CTR basso)
2. Genera una `DecisionLog` con hypothesis e reasoning
3. L'operatore vede la decisione su `/api/decisions/pending`
4. Approva via `POST /api/decisions/{id}/apply`
5. Il sistema applica l'azione e la logga nell'audit trail

### AUTO Mode
Il sistema applica automaticamente solo azioni sicure e reversibili.

```bash
# In .env:
OPERATION_MODE=auto
```

Azioni sicure in Auto Mode:
- ✅ Pausa ad con CTR < soglia
- ✅ Pausa ad con CPL > 2x media
- ✅ Aumenta budget vincente (max +20%)
- ✅ Genera nuove varianti copy
- ✅ Crea A/B test landing
- ❌ Lancia nuove campagne (richiede approvazione)
- ❌ Cambia targeting drasticamente
- ❌ Cancella entità

---

## Workflow Completo – Prima Campagna

```bash
# 1. Genera campagna per un quartiere e segmento
curl -X POST http://localhost:8000/api/campaigns/generate \
  -H "Content-Type: application/json" \
  -d '{"quartiere": "Brera", "seller_segment": "max_price", "budget": 20.0}'

# 2. Risposta include:
# - campaign_id (salvata in DB come "draft")
# - copy_package (10 ads, 5 hook, 5 headline, video scripts, image concepts)
# - offer (titolo, promessa, contenuto)
# - landing_url (URL su Replit)
# - audiences (lista pubblici consigliati)
# - next_steps (cosa fare ora)

# 3. Scansiona competitor
curl -X POST http://localhost:8000/api/competitors/scan

# 4. Analizza segnali di vendita imminente nel quartiere
curl -X POST "http://localhost:8000/api/signals/scan" \
  -H "Content-Type: application/json" \
  -d '["Brera", "Porta Venezia", "Navigli"]'

# 5. Dashboard report
curl http://localhost:8000/api/reports/dashboard
```

---

## Quartieri Supportati

| Quartiere | Tier | Prezzo medio/mq |
|-----------|------|----------------|
| Centro Storico | premium | €9.500 |
| Brera | premium | €9.200 |
| Porta Nuova | premium | €10.000 |
| CityLife | premium | €9.800 |
| Garibaldi | alto | €8.500 |
| Porta Venezia | alto | €7.500 |
| Porta Romana | alto | €7.200 |
| Navigli | medio-alto | €6.500 |
| Isola | medio-alto | €6.800 |
| Nolo | medio-alto | €5.700 |
| Fiera | medio-alto | €5.800 |
| Città Studi | medio | €5.500 |
| Lambrate | medio | €5.200 |
| Bicocca | medio | €4.800 |
| San Siro | medio | €5.000 |
| Zona Certosa | medio | €4.500 |
| Barona | medio | €4.200 |
| Corvetto | medio | €4.100 |
| Lorenteggio | medio-basso | €4.000 |

---

## Segmenti Venditori

| Segmento | Label | Leva principale |
|----------|-------|----------------|
| `fast_seller` | Vende Veloce | Urgenza → acquirenti pronti |
| `max_price` | Massimizza Prezzo | Loss aversion → non svendere |
| `heir` | Erede | Semplicità → gestiamo tutto |
| `separation` | Separazione | Discrezione → soluzione rapida |
| `vacant_property` | Immobile Sfitto | Costo → smetti di perdere soldi |
| `old_listing` | Annuncio Vecchio | Problem-solving → capiamo perché |
| `failed_sale` | Vendita Fallita | Fiducia → approccio diverso |
| `renovation` | Da Ristrutturare | Convenienza → compratori specializzati |
| `investor` | Investitore | ROI → timing ottimale |
| `dissatisfied` | Insoddisfatto | Confronto → cosa faremmo diversamente |

---

## Segnali di Vendita Imminente

Il sistema identifica proprietari ad alta probabilità di vendita.

| Segnale | Score Probabilità | Urgenza |
|---------|------------------|---------|
| Annuncio vecchio > 90gg | 0.75 | 0.70 |
| Prezzo ribassato | 0.65 | 0.75 |
| Cambio agenzia | 0.70 | 0.65 |
| Proprietà sfitto | 0.60 | 0.55 |
| Segnale eredità | 0.80 | 0.60 |
| Rimessa in vendita | 0.72 | 0.68 |
| Immobile da ristrutturare | 0.55 | 0.45 |

**Fonti lecite utilizzate:**
- Portali immobiliari pubblici (annunci pubblici)
- Pattern di annunci vecchi o ribassati
- Rilevazione cambio agenzia (stesso indirizzo, agenzia diversa)

**Fonti NON utilizzate (non lecite):**
- Dati catastali privati
- Dati INPS/previdenziali
- Social media privati
- Qualsiasi dato personale non pubblico

---

## Decision Engine – Regole

| Condizione | Azione | Mode |
|-----------|--------|------|
| CTR < 0.5% AND impressioni > 1000 | Genera nuovi hook/copy | Auto |
| CTR > 2% AND conv < 2% | Crea A/B test landing | Suggest |
| CPL > 2x media AND lead > 5 | Pausa ad o ottimizza targeting | Auto (pausa) / Suggest (targeting) |
| Lead economici + qualità sospetta | Aggiungi domanda qualificante | Suggest |
| Ad vincente + CTR > 2.5% + lead > 5 | Aumenta budget max +20% | Auto |
| Zona con > 3 segnali | Suggerisce campagna dedicata | Suggest |

Ogni decisione è:
- Tracciata con timestamp e reasoning
- Reversibile via `/api/decisions/{id}/revert`
- Collegata a un'ipotesi precisa
- Loggata nell'audit trail

---

## Integrazioni Esterne – TODO

### Meta Ads API
```python
# modules/ads_copy_generator/generator.py
# TODO: Sostituire _mock_insights() con chiamate reali
# Credenziali: META_ACCESS_TOKEN + META_AD_ACCOUNT_ID

# from facebook_business.api import FacebookAdsApi
# FacebookAdsApi.init(META_APP_ID, META_APP_SECRET, META_ACCESS_TOKEN)
```

### Replit (Landing Deploy)
```python
# modules/landing_generator/generator.py → deploy_to_replit()
# TODO: Quando Replit Deployments API sarà pubblica
# Attuale workaround: salva HTML localmente → git push → Replit auto-deploy
```

### CRM (HubSpot / Pipedrive / Webhook)
```python
# modules/lead_manager/manager.py
# Configura nel .env: HUBSPOT_API_KEY o PIPEDRIVE_API_KEY o CRM_WEBHOOK_URL
# Implementazione pronta, richiede solo credenziali
```

### Segnali di Vendita – Fonti Reali
```python
# modules/imminent_sale_signal_analyzer/analyzer.py
# TODO: Integrare con API immobiliare.it o Casafari (servizio dati professionale)
# Attuale: mock strutturato che mostra come il sistema processerebbe i dati
```

---

## API Reference

### Campagne e Copy
```
POST /api/campaigns/generate           # Campagna completa
POST /api/campaigns/generate/multi-zone  # Multi-quartiere
POST /api/campaigns/copy/generate      # Solo copy
POST /api/campaigns/copy/hooks         # Solo hook
POST /api/campaigns/copy/score         # Score pre-lancio (0-100)
POST /api/campaigns/copy/video-scripts # Script video
POST /api/campaigns/offers/generate    # Offerte e lead magnet
GET  /api/campaigns/zones              # Lista quartieri
GET  /api/campaigns/segments           # Lista segmenti
```

### Lead
```
POST /api/leads/submit                 # Form submission landing
GET  /api/leads/                       # Lista lead con filtri
GET  /api/leads/priority               # Lead da contattare ora
PATCH /api/leads/{id}/status           # Aggiorna stato
POST /api/leads/{id}/sync-crm          # Sync manuale CRM
```

### Landing Pages
```
POST /api/landing/create               # Crea + deploya landing
GET  /api/landing/                     # Lista landing
GET  /api/landing/{id}/analyze         # Analisi + suggerimenti
POST /api/landing/{id}/ab-test         # Crea A/B test
POST /api/landing/{variant_id}/visit   # Traccia visita
POST /api/landing/{variant_id}/convert # Traccia conversione
```

### Analytics & Diagnosi
```
POST /api/analytics/collect/campaigns  # Pull Meta Ads data
GET  /api/analytics/diagnose/{id}      # Diagnosi campagna
GET  /api/analytics/performance-report # Report aggregato
```

### Decision Engine
```
POST /api/decisions/run-cycle          # Ciclo ottimizzazione manuale
GET  /api/decisions/pending            # Decisioni da approvare
POST /api/decisions/{id}/apply         # Approva decisione
POST /api/decisions/{id}/revert        # Annulla decisione
```

### Segnali Vendita
```
POST /api/signals/scan                 # Scansione segnali
GET  /api/signals/high-priority        # Segnali prioritari
GET  /api/signals/campaign-brief/{zone} # Brief campagna da segnali
```

### Competitor
```
POST /api/competitors/scan             # Scansione Meta Ad Library
POST /api/competitors/identify-winners # Classifica vincenti
POST /api/competitors/extract-patterns # Estrai pattern
POST /api/competitors/generate-inspired-copy # Copy originale
GET  /api/competitors/ads              # Lista ads competitor
GET  /api/competitors/patterns         # Lista pattern
```

### Esperimenti A/B
```
POST /api/experiments/evaluate-all     # Valuta tutti
GET  /api/experiments/running          # In corso
GET  /api/experiments/concluded        # Conclusi
POST /api/experiments/{id}/start       # Avvia
GET  /api/experiments/{id}/evaluate    # Valuta singolo
```

### Report
```
GET  /api/reports/dashboard            # Dashboard completo
GET  /api/reports/campaigns            # Report campagne
GET  /api/reports/leads                # Report lead
GET  /api/reports/signals              # Report segnali
GET  /api/reports/top-performers       # Ads migliori
GET  /api/reports/worst-performers     # Ads da pausare
GET  /api/reports/learning-log         # Log apprendimento
```

---

## Scheduler Jobs

| Job | Intervallo | Descrizione |
|-----|-----------|-------------|
| collect_analytics | ogni 30 min | Scarica metriche da Meta |
| optimization_cycle | ogni 60 min | Decision engine |
| competitor_scan | ogni 24h | Scansione Ad Library |
| signal_scan | ogni 48h | Segnali vendita imminente |
| daily_report | ogni mattina 08:00 | Report Slack |
| evaluate_experiments | ogni 1h | Valuta A/B test |

---

## Diagnosi Automatica

| Scenario | Diagnosi | Azione |
|----------|----------|--------|
| CTR < 0.5% | Problema creativo / hook | Genera nuovi copy |
| CTR alto + conv bassa | Mismatch ad-landing | A/B test headline landing |
| CPL alto + CTR ok | Problema targeting/CPM | Ottimizza pubblico |
| Lead economici | Qualità sospetta | Aggiungi domanda qualificante |
| Form starts alti + submit bassi | Form troppo lungo | Riduci a 3 campi |
| Testimonianze sotto conv bassa | Mancanza fiducia | Sposta testimonials sopra form |

---

## Privacy & Compliance

- Tutti i dati raccolti rispettano GDPR (Art. 13 informativa sul form)
- Nessuna profilazione basata su caratteristiche protette (età, etnia, stato familiare)
- Meta Housing Ads: categoria HOUSING applicata automaticamente
- Segnali di vendita: solo fonti pubbliche e lecite
- Dati lead: conservati nel proprio database, non ceduti a terzi
- Audit trail completo: ogni azione del sistema è tracciata e reversibile

---

## Priorità di Sviluppo Completate

1. ✅ Schema database completo
2. ✅ Raccolta dati e analytics
3. ✅ Generazione copy e creatività
4. ✅ Generazione offerte e lead magnet
5. ✅ Generazione landing page
6. ✅ Modulo segnali di vendita imminente
7. ✅ Decision engine con regole chiare
8. ✅ Gestione lead + CRM sync
9. ✅ Analisi competitor + estrazione pattern
10. ✅ Reporting e learning log
11. ✅ Scheduler automatico
12. ✅ A/B testing infrastruttura
13. ✅ Audit trail completo

## Prossimi Step (TODO per produzione)

- [ ] Collegare Meta Ads API con credenziali reali
- [ ] Configurare Pixel Meta sulla landing
- [ ] Integrare CRM (HubSpot o Pipedrive)
- [ ] Deploy Replit + configurare GROWTH_API_BASE nel template JS
- [ ] Accordo commerciale con portale dati immobiliari (Casafari o immobiliare.it API)
- [ ] Setup notifiche Slack
- [ ] Aggiungere autenticazione API (JWT o API key)
- [ ] Rate limiting sulla route `/api/leads/submit`
- [ ] Migrazioni Alembic per DB changes
