# AI Real Estate Marketing Automation — Architecture

## Sistema Overview

Sistema modulare di marketing automation per agenzia immobiliare a Milano.
Obiettivo: generare lead di proprietari intenzionati a vendere casa.

---

## Layer Stack

```
┌─────────────────────────────────────────────────────────────────┐
│                        ORCHESTRATION LAYER                       │
│                    decision_engine + scheduler                   │
└─────────────────────────────────────────────────────────────────┘
          │                    │                    │
          ▼                    ▼                    ▼
┌──────────────┐    ┌──────────────────┐   ┌──────────────────┐
│  GENERATION  │    │    INTELLIGENCE  │   │    MANAGEMENT    │
│    LAYER     │    │      LAYER       │   │      LAYER       │
├──────────────┤    ├──────────────────┤   ├──────────────────┤
│ads_copy_gen  │    │competitor_anal.  │   │audience_manager  │
│creative_gen  │    │imminent_signal   │   │experiment_mgr    │
│landing_gen   │    │analytics_coll.   │   │lead_manager      │
│offer_gen     │    │decision_engine   │   │campaign_gen      │
│              │    │reporting         │   │                  │
└──────────────┘    └──────────────────┘   └──────────────────┘
          │                    │                    │
          └────────────────────┼────────────────────┘
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                          CORE LAYER                              │
│         database / event_bus / config / api_clients              │
└─────────────────────────────────────────────────────────────────┘
          │                    │                    │
          ▼                    ▼                    ▼
┌──────────────┐    ┌──────────────────┐   ┌──────────────────┐
│  PostgreSQL  │    │   Meta Ads API   │   │   Claude API     │
│  (Supabase)  │    │   Graph API      │   │   Anthropic      │
└──────────────┘    └──────────────────┘   └──────────────────┘
```

---

## Moduli — Responsabilità

### GENERATION LAYER

| Modulo | Input | Output | Trigger |
|--------|-------|--------|---------|
| `ads_copy_generator` | audience_segment, offer_type, zona | AdsCopy variants (titolo, testo, CTA) | schedule / experiment |
| `creative_generator` | ads_copy, brand_assets, format | Immagini/video creatives per Meta | ads_copy ready |
| `landing_generator` | offer_type, zona, audience | HTML landing page deployata su Replit | campaign_start |
| `offer_generator` | zona, proprietà_type, audience | Lead magnet (valutazione, report zona) | landing_request |

### INTELLIGENCE LAYER

| Modulo | Input | Output | Trigger |
|--------|-------|--------|---------|
| `competitor_ad_analyzer` | Meta Ad Library URLs, keywords | competitor_insights (messaggi, creatività, offerte) | schedule giornaliero |
| `imminent_sale_signal_analyzer` | zone Milano, dati catastali, social signals | lista proprietari high-intent | schedule settimanale |
| `analytics_collector` | Meta Ads API, landing page events | performance metrics normalizzati | schedule ogni ora |
| `decision_engine` | analytics, experiments, signals | azioni raccomandate (scala, pausa, ottimizza) | post-analytics |
| `reporting` | tutti i dati aggregati | report PDF/dashboard | schedule + on-demand |

### MANAGEMENT LAYER

| Modulo | Input | Output | Trigger |
|--------|-------|--------|---------|
| `audience_manager` | imminent_signals, CRM data, Meta audiences | audience segments aggiornati su Meta | signals + schedule |
| `experiment_manager` | campagne attive, hypothesis | A/B test configurati, vincitore scelto | decision_engine |
| `lead_manager` | form submissions, pixel events | lead qualificati nel CRM, follow-up | landing events |
| `campaign_generator` | audience, offer, creative, budget | campagna Meta completa pubblicata | decision_engine |

---

## Data Flow Principale

```
1. DISCOVERY CYCLE (giornaliero)
   competitor_ad_analyzer ──► decision_engine
   imminent_sale_signal_analyzer ──► audience_manager ──► Meta Custom Audiences

2. CAMPAIGN CREATION CYCLE (on-demand / weekly)
   decision_engine
     ──► offer_generator ──► landing_generator ──► [URL landing page]
     ──► ads_copy_generator ──► [copy variants]
     ──► creative_generator ──► [creative assets]
     ──► campaign_generator ──► Meta Ads API ──► [campagna live]

3. MONITORING CYCLE (ogni ora)
   analytics_collector ──► PostgreSQL
   decision_engine ──► experiment_manager (A/B test evaluation)
   decision_engine ──► campaign_generator (ottimizzazioni)

4. LEAD CAPTURE CYCLE (real-time)
   Landing Page ──► lead_manager ──► PostgreSQL ──► CRM/WhatsApp

5. REPORTING CYCLE (giornaliero/settimanale)
   reporting ──► PDF/Dashboard ──► email/Slack
```

---

## Event Bus — Tipi di Evento

```
marketing.ads.copy_generated
marketing.ads.creative_generated
marketing.campaign.created
marketing.campaign.updated
marketing.campaign.paused
marketing.landing.deployed
marketing.landing.form_submitted
marketing.lead.captured
marketing.lead.qualified
marketing.analytics.collected
marketing.competitor.insights_ready
marketing.signal.high_intent_detected
marketing.experiment.started
marketing.experiment.winner_selected
marketing.decision.action_recommended
marketing.report.generated
```

---

## Struttura Cartelle

```
marketing_ai/
├── __init__.py
├── main.py                          # Entry point
├── config/
│   ├── settings.py                  # Config centrale (env vars)
│   ├── logging.py                   # Logger configurato
│   └── constants.py                 # Zone Milano, audience types, ecc.
│
├── core/
│   ├── __init__.py
│   ├── database.py                  # Connessione PostgreSQL / Supabase
│   ├── event_bus.py                 # Pub/Sub interno asincrono
│   ├── base_module.py               # Classe base per tutti i moduli
│   ├── api_clients/
│   │   ├── meta_ads_client.py       # Meta Ads API wrapper
│   │   ├── claude_client.py         # Anthropic API wrapper
│   │   ├── replit_client.py         # Deploy landing pages
│   │   └── supabase_client.py       # Supabase REST client
│   └── models/                      # Pydantic models condivisi
│       ├── campaign.py
│       ├── lead.py
│       ├── analytics.py
│       ├── audience.py
│       └── experiment.py
│
├── modules/
│   ├── ads_copy_generator/
│   │   ├── __init__.py
│   │   ├── generator.py             # Logica principale
│   │   ├── prompts.py               # Prompt templates Claude
│   │   └── schemas.py               # Input/output types
│   ├── creative_generator/
│   │   ├── generator.py
│   │   ├── templates/               # Template creatività
│   │   └── schemas.py
│   ├── landing_generator/
│   │   ├── generator.py
│   │   ├── templates/               # HTML templates landing
│   │   │   ├── valutazione.html
│   │   │   ├── report_zona.html
│   │   │   └── base.html
│   │   └── schemas.py
│   ├── offer_generator/
│   │   ├── generator.py
│   │   ├── prompts.py
│   │   └── schemas.py
│   ├── audience_manager/
│   │   ├── manager.py
│   │   ├── segmenter.py             # Logica segmentazione
│   │   └── schemas.py
│   ├── competitor_ad_analyzer/
│   │   ├── analyzer.py
│   │   ├── scraper.py               # Meta Ad Library scraper
│   │   ├── prompts.py
│   │   └── schemas.py
│   ├── imminent_sale_signal_analyzer/
│   │   ├── analyzer.py
│   │   ├── signal_sources.py        # Fonti: catasto, social, ecc.
│   │   ├── prompts.py
│   │   └── schemas.py
│   ├── analytics_collector/
│   │   ├── collector.py
│   │   ├── normalizer.py            # Normalizza metriche
│   │   └── schemas.py
│   ├── experiment_manager/
│   │   ├── manager.py
│   │   ├── statistical_engine.py    # Calcolo significatività
│   │   └── schemas.py
│   ├── decision_engine/
│   │   ├── engine.py
│   │   ├── rules.py                 # Regole decisionali
│   │   ├── prompts.py
│   │   └── schemas.py
│   ├── lead_manager/
│   │   ├── manager.py
│   │   ├── qualifier.py             # Lead scoring
│   │   ├── notifier.py              # WhatsApp/email
│   │   └── schemas.py
│   ├── campaign_generator/
│   │   ├── generator.py
│   │   ├── budget_optimizer.py
│   │   └── schemas.py
│   ├── scheduler/
│   │   ├── scheduler.py             # APScheduler config
│   │   └── jobs.py                  # Definizione tutti i job
│   └── reporting/
│       ├── reporter.py
│       ├── templates/               # Jinja2 report templates
│       └── schemas.py
│
├── database/
│   ├── migrations/
│   │   ├── 001_initial_schema.sql
│   │   ├── 002_analytics_tables.sql
│   │   └── 003_experiments_tables.sql
│   └── seeds/
│       ├── zones_milan.sql
│       └── audience_templates.sql
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── scripts/
│   ├── setup_db.py
│   ├── seed_data.py
│   └── deploy_landing.py
│
├── infrastructure/
│   ├── docker-compose.yml
│   └── Dockerfile
│
├── requirements.txt
├── .env.example
└── README.md
```
