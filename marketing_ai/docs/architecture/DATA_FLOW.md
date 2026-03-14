# Data Flow — AI Real Estate Marketing Automation

## Cicli Operativi

---

### CICLO 1 — Discovery (giornaliero, 06:00)

```
scheduler
  └─► competitor_ad_analyzer.run_analysis()
        ├─► Meta Ad Library API → scarica annunci competitor
        ├─► ClaudeClient.generate_structured() → estrae insights
        ├─► PostgreSQL → salva competitor_analysis_reports
        └─► EventBus.publish("marketing.competitor.insights_ready")
              └─► decision_engine (ascolta evento, aggiorna contesto)
```

---

### CICLO 2 — Segnali Zona (settimanale, lunedì 07:00)

```
scheduler
  └─► imminent_sale_signal_analyzer.analyze_all_zones()
        ├─► _collect_all_signals() → stagionalità + dati demografici + portali
        ├─► ClaudeClient.generate_structured() → interpreta segnali
        ├─► PostgreSQL → salva signal_analysis_results
        └─► EventBus.publish("marketing.signal.high_intent_detected")
              └─► audience_manager (ascolta → aggiorna Custom Audiences Meta)
```

---

### CICLO 3 — Creazione Campagna (on-demand dal decision_engine)

```
decision_engine.run()
  └─► actions: [CREATE_CAMPAIGN per zona X con offer Y]
        │
        ├─► offer_generator.generate()
        │     └─► ClaudeClient → descrizione offerta + benefici
        │
        ├─► ads_copy_generator.generate()
        │     └─► ClaudeClient → 3 varianti copy (headline/text/CTA)
        │         └─► EventBus.publish("marketing.ads.copy_generated")
        │
        ├─► landing_generator.generate_and_deploy()
        │     ├─► Jinja2 → render HTML personalizzato
        │     ├─► Replit API → deploy landing
        │     └─► EventBus.publish("marketing.landing.deployed")
        │
        └─► campaign_generator.create_campaign()
              ├─► Meta API: POST /campaigns
              ├─► Meta API: POST /adsets (targeting per zona/audience)
              ├─► Meta API: POST /adcreatives (copy + landing URL)
              ├─► Meta API: POST /ads (collega creative ad adset)
              ├─► PostgreSQL → salva campaigns
              └─► EventBus.publish("marketing.campaign.created")
```

---

### CICLO 4 — Monitoring (ogni ora)

```
scheduler
  └─► analytics_collector.collect_all()
        ├─► PostgreSQL → legge campagne attive
        ├─► Meta Insights API → scarica metriche ieri per ogni campagna
        ├─► PostgreSQL → INSERT/UPDATE campaign_metrics
        └─► EventBus.publish("marketing.analytics.collected")

  └─► decision_engine.run() (ogni 90 min)
        ├─► PostgreSQL → legge metriche 7gg + esperimenti + segnali
        ├─► ClaudeClient → analisi AI
        ├─► PostgreSQL → salva decision_reports
        ├─► [auto] campaign_generator.pause_campaign() → se CPL > soglia
        ├─► [auto] campaign_generator.scale_budget() → se CPL < target, scala +20%
        └─► EventBus.publish("marketing.decision.action_recommended")
```

---

### CICLO 5 — Lead Capture (real-time)

```
Landing Page (browser utente)
  └─► POST /webhook/lead → FastAPI endpoint
        └─► lead_manager.process_submission(LeadFormSubmission)
              ├─► LeadQualifier.score() → calcola score 0-100
              ├─► PostgreSQL → INSERT leads
              ├─► LeadNotifier.notify_new_lead()
              │     └─► UltraMsg API → WhatsApp all'agente
              ├─► EventBus.publish("marketing.lead.captured")
              └─► [se score >= 70] EventBus.publish("marketing.lead.qualified")
```

---

### CICLO 6 — A/B Test (ogni 2 ore)

```
scheduler
  └─► experiment_manager.evaluate_all_running()
        ├─► PostgreSQL → legge experiments status='running'
        ├─► PostgreSQL → refresh metriche per ogni variant
        ├─► StatisticalEngine.evaluate() → test Z su conversion rate
        ├─► [se vincitore] PostgreSQL → UPDATE experiments SET winner
        └─► [se vincitore] EventBus.publish("marketing.experiment.winner_selected")
              └─► decision_engine (ascolta → usa copy/creative vincente nelle nuove campagne)
```

---

### CICLO 7 — Reporting (08:00 giornaliero, 09:00 lunedì)

```
scheduler
  └─► reporting.generate_daily_report()
        ├─► PostgreSQL → aggrega metriche da v_campaign_performance_30d
        ├─► PostgreSQL → leads per zona da v_leads_by_zona
        ├─► PostgreSQL → funnel landing da v_landing_funnel
        ├─► ClaudeClient → genera executive summary testuale
        ├─► Jinja2 → render HTML report
        └─► notifier → email/WhatsApp PDF report
```

---

## Schema Dati — Relazioni Chiave

```
campaigns (1) ──────────── (N) campaign_metrics
campaigns (1) ──────────── (N) ads_copy_variants
campaigns (1) ──────────── (N) experiments
campaigns (N) ──────────── (N) landing_pages  [via utm_campaign]
landing_pages (1) ─────── (N) landing_page_events
landing_pages (1) ─────── (N) leads
leads (N) ─────────────── (1) campaigns
experiments (1) ────────── (N) [variants in JSONB]
```

---

## Interfacce Modulo

| Da | A | Mezzo | Tipo |
|----|----|-------|------|
| scheduler | tutti | direct call | sync |
| decision_engine | campaign_generator | direct call | async |
| decision_engine | experiment_manager | direct call | async |
| campaign_generator | meta_ads_client | HTTP | async |
| analytics_collector | meta_ads_client | HTTP | async |
| competitor_ad_analyzer | meta_ads_client | HTTP | async |
| landing_generator | replit_client | HTTP | async |
| lead_manager | notifier | HTTP | async |
| ogni modulo | decision_engine | event_bus | pub/sub |
| ogni modulo | database | SQLAlchemy | async |
