-- ============================================================
-- Schema iniziale — AI Real Estate Marketing Automation
-- PostgreSQL 15+ / Supabase
-- ============================================================

-- Abilita estensioni
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";   -- ricerca testo

-- ============================================================
-- CAMPAIGNS
-- ============================================================

CREATE TABLE IF NOT EXISTS campaigns (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    meta_campaign_id    VARCHAR(64) UNIQUE,
    name                VARCHAR(255) NOT NULL,
    status              VARCHAR(32)  NOT NULL DEFAULT 'DRAFT'
                            CHECK (status IN ('DRAFT','ACTIVE','PAUSED','DELETED','ARCHIVED')),
    objective           VARCHAR(64)  NOT NULL,
    offer_type          VARCHAR(64)  NOT NULL,
    audience_type       VARCHAR(64)  NOT NULL,
    zona                VARCHAR(128) NOT NULL,
    daily_budget_eur    NUMERIC(10,2) NOT NULL DEFAULT 20.0,
    total_spend_eur     NUMERIC(12,2) NOT NULL DEFAULT 0.0,
    impressions         BIGINT       NOT NULL DEFAULT 0,
    clicks              INTEGER      NOT NULL DEFAULT 0,
    leads               INTEGER      NOT NULL DEFAULT 0,
    cost_per_lead       NUMERIC(10,2),
    meta_data           JSONB        NOT NULL DEFAULT '{}',
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_campaigns_status         ON campaigns(status);
CREATE INDEX idx_campaigns_zona           ON campaigns(zona);
CREATE INDEX idx_campaigns_audience_type  ON campaigns(audience_type);
CREATE INDEX idx_campaigns_offer_type     ON campaigns(offer_type);
CREATE INDEX idx_campaigns_created_at     ON campaigns(created_at DESC);

-- ============================================================
-- ADS COPY VARIANTS
-- ============================================================

CREATE TABLE IF NOT EXISTS ads_copy_variants (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    campaign_id         UUID REFERENCES campaigns(id) ON DELETE SET NULL,
    zona                VARCHAR(128) NOT NULL,
    audience_type       VARCHAR(64)  NOT NULL,
    offer_type          VARCHAR(64)  NOT NULL,
    tone                VARCHAR(32)  NOT NULL DEFAULT 'professionale',
    headline            VARCHAR(40)  NOT NULL,
    primary_text        VARCHAR(125) NOT NULL,
    description         VARCHAR(30),
    cta                 VARCHAR(32)  NOT NULL,
    hook                VARCHAR(128),
    unique_value_prop   VARCHAR(255),
    -- Performance (se usato in campagna)
    meta_ad_id          VARCHAR(64),
    impressions         BIGINT       DEFAULT 0,
    clicks              INTEGER      DEFAULT 0,
    leads               INTEGER      DEFAULT 0,
    ctr                 NUMERIC(6,4) DEFAULT 0,
    cpl                 NUMERIC(10,2),
    is_winner           BOOLEAN      DEFAULT FALSE,
    in_use              BOOLEAN      DEFAULT FALSE,
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_copy_variants_zona     ON ads_copy_variants(zona);
CREATE INDEX idx_copy_variants_offer    ON ads_copy_variants(offer_type);
CREATE INDEX idx_copy_variants_winner   ON ads_copy_variants(is_winner) WHERE is_winner = TRUE;

-- ============================================================
-- LANDING PAGES
-- ============================================================

CREATE TABLE IF NOT EXISTS landing_pages (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    slug                VARCHAR(128) UNIQUE NOT NULL,
    offer_type          VARCHAR(64)  NOT NULL,
    zona                VARCHAR(128) NOT NULL,
    audience_type       VARCHAR(64)  NOT NULL,
    url                 TEXT         NOT NULL,
    headline            VARCHAR(255) NOT NULL,
    is_active           BOOLEAN      NOT NULL DEFAULT TRUE,
    -- Metriche aggregate
    pageviews           INTEGER      NOT NULL DEFAULT 0,
    unique_visitors     INTEGER      NOT NULL DEFAULT 0,
    form_starts         INTEGER      NOT NULL DEFAULT 0,
    form_submissions    INTEGER      NOT NULL DEFAULT 0,
    conversion_rate     NUMERIC(6,4) GENERATED ALWAYS AS (
                            CASE WHEN pageviews > 0
                                 THEN form_submissions::NUMERIC / pageviews
                                 ELSE 0 END
                        ) STORED,
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_landings_zona      ON landing_pages(zona);
CREATE INDEX idx_landings_active    ON landing_pages(is_active) WHERE is_active = TRUE;
CREATE INDEX idx_landings_offer     ON landing_pages(offer_type);

-- ============================================================
-- LEADS
-- ============================================================

CREATE TABLE IF NOT EXISTS leads (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    -- Dati contatto
    first_name              VARCHAR(64)  NOT NULL,
    last_name               VARCHAR(64),
    phone                   VARCHAR(32)  NOT NULL,
    email                   VARCHAR(255),
    -- Proprietà
    property_type           VARCHAR(64),
    property_address        TEXT,
    property_zona           VARCHAR(128),
    estimated_sqm           INTEGER,
    estimated_rooms         SMALLINT,
    -- Intenzione vendita
    selling_timeframe       VARCHAR(32),
    current_status          VARCHAR(64),
    -- Tracciamento campagna
    source_campaign_id      UUID REFERENCES campaigns(id) ON DELETE SET NULL,
    source_meta_campaign_id VARCHAR(64),
    source_adset_id         VARCHAR(64),
    source_ad_id            VARCHAR(64),
    offer_type              VARCHAR(64),
    landing_url             TEXT,
    utm_source              VARCHAR(128),
    utm_campaign            VARCHAR(128),
    utm_content             VARCHAR(128),
    -- CRM
    status                  VARCHAR(32) NOT NULL DEFAULT 'new'
                                CHECK (status IN ('new','contacted','qualified','appointment_set',
                                                   'valuation_done','mandate_signed','lost')),
    lead_score              SMALLINT CHECK (lead_score BETWEEN 0 AND 100),
    assigned_agent          VARCHAR(128),
    notes                   TEXT,
    -- Metadata
    ip_address              INET,
    user_agent              TEXT,
    -- Timestamps
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_contacted_at       TIMESTAMPTZ,
    extra                   JSONB NOT NULL DEFAULT '{}'
);

CREATE INDEX idx_leads_status           ON leads(status);
CREATE INDEX idx_leads_zona             ON leads(property_zona);
CREATE INDEX idx_leads_score            ON leads(lead_score DESC);
CREATE INDEX idx_leads_created_at       ON leads(created_at DESC);
CREATE INDEX idx_leads_utm_campaign     ON leads(utm_campaign);
CREATE INDEX idx_leads_phone            ON leads(phone);

-- ============================================================
-- CAMPAIGN METRICS (snapshot giornaliero)
-- ============================================================

CREATE TABLE IF NOT EXISTS campaign_metrics (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    campaign_id         UUID REFERENCES campaigns(id) ON DELETE CASCADE,
    meta_campaign_id    VARCHAR(64)  NOT NULL,
    snapshot_date       DATE         NOT NULL,
    -- Volume
    impressions         BIGINT       NOT NULL DEFAULT 0,
    reach               BIGINT       NOT NULL DEFAULT 0,
    frequency           NUMERIC(6,2) NOT NULL DEFAULT 0,
    clicks              INTEGER      NOT NULL DEFAULT 0,
    unique_clicks       INTEGER      NOT NULL DEFAULT 0,
    -- Costi
    spend_eur           NUMERIC(12,4) NOT NULL DEFAULT 0,
    cpm                 NUMERIC(10,4) NOT NULL DEFAULT 0,
    cpc                 NUMERIC(10,4) NOT NULL DEFAULT 0,
    ctr                 NUMERIC(8,4)  NOT NULL DEFAULT 0,
    -- Conversioni
    leads               INTEGER      NOT NULL DEFAULT 0,
    cost_per_lead       NUMERIC(10,4),
    landing_page_views  INTEGER      NOT NULL DEFAULT 0,
    -- Video
    video_views_3s      INTEGER      NOT NULL DEFAULT 0,
    video_views_thruplay INTEGER     NOT NULL DEFAULT 0,
    -- Qualità
    relevance_score     NUMERIC(4,2),
    quality_ranking     VARCHAR(32),
    engagement_ranking  VARCHAR(32),
    -- Raw
    raw_data            JSONB        NOT NULL DEFAULT '{}',
    collected_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    UNIQUE (meta_campaign_id, snapshot_date)
);

CREATE INDEX idx_metrics_campaign_id    ON campaign_metrics(campaign_id);
CREATE INDEX idx_metrics_snapshot_date  ON campaign_metrics(snapshot_date DESC);
CREATE INDEX idx_metrics_meta_id        ON campaign_metrics(meta_campaign_id);

-- ============================================================
-- LANDING PAGE EVENTS
-- ============================================================

CREATE TABLE IF NOT EXISTS landing_page_events (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    landing_id      UUID REFERENCES landing_pages(id) ON DELETE CASCADE,
    event_type      VARCHAR(32) NOT NULL,  -- pageview|scroll_50|form_start|form_submit
    session_id      VARCHAR(64) NOT NULL,
    campaign_id     VARCHAR(64),
    utm_source      VARCHAR(128),
    utm_campaign    VARCHAR(128),
    utm_content     VARCHAR(128),
    device_type     VARCHAR(16),           -- mobile|desktop|tablet
    country         VARCHAR(4),
    occurred_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_lp_events_landing_id   ON landing_page_events(landing_id);
CREATE INDEX idx_lp_events_event_type   ON landing_page_events(event_type);
CREATE INDEX idx_lp_events_occurred_at  ON landing_page_events(occurred_at DESC);

-- ============================================================
-- EXPERIMENTS (A/B TEST)
-- ============================================================

CREATE TABLE IF NOT EXISTS experiments (
    id                          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name                        VARCHAR(255) NOT NULL,
    experiment_type             VARCHAR(32)  NOT NULL,
    hypothesis                  TEXT         NOT NULL,
    campaign_id                 UUID REFERENCES campaigns(id),
    status                      VARCHAR(32)  NOT NULL DEFAULT 'draft'
                                    CHECK (status IN ('draft','running','paused','concluded','winner_selected')),
    primary_metric              VARCHAR(32)  NOT NULL DEFAULT 'cpl',
    min_impressions_per_variant INTEGER      NOT NULL DEFAULT 1000,
    significance_threshold      NUMERIC(4,3) NOT NULL DEFAULT 0.95,
    winner_variant_id           VARCHAR(64),
    winner_confidence           NUMERIC(5,4),
    decision_rationale          TEXT,
    variants_json               JSONB        NOT NULL DEFAULT '[]',
    started_at                  TIMESTAMPTZ,
    concluded_at                TIMESTAMPTZ,
    created_at                  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_experiments_status     ON experiments(status);
CREATE INDEX idx_experiments_campaign   ON experiments(campaign_id);

-- ============================================================
-- COMPETITOR ANALYSIS REPORTS
-- ============================================================

CREATE TABLE IF NOT EXISTS competitor_analysis_reports (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ads_analyzed    INTEGER      NOT NULL DEFAULT 0,
    insights_json   JSONB        NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_competitor_reports_created ON competitor_analysis_reports(created_at DESC);

-- ============================================================
-- SIGNAL ANALYSIS RESULTS
-- ============================================================

CREATE TABLE IF NOT EXISTS signal_analysis_results (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    total_signals           INTEGER      NOT NULL DEFAULT 0,
    top_zones               TEXT[]       NOT NULL DEFAULT '{}',
    high_intent_estimate    INTEGER      NOT NULL DEFAULT 0,
    zone_scores_json        JSONB        NOT NULL DEFAULT '{}',
    recommendations         TEXT[]       NOT NULL DEFAULT '{}',
    created_at              TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_signal_results_created ON signal_analysis_results(created_at DESC);

-- ============================================================
-- ACCOUNT DAILY SUMMARY
-- ============================================================

CREATE TABLE IF NOT EXISTS account_daily_summary (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    summary_date        DATE         NOT NULL UNIQUE,
    total_spend_eur     NUMERIC(12,4) NOT NULL DEFAULT 0,
    total_impressions   BIGINT       NOT NULL DEFAULT 0,
    total_clicks        INTEGER      NOT NULL DEFAULT 0,
    total_leads         INTEGER      NOT NULL DEFAULT 0,
    avg_cpl             NUMERIC(10,4),
    raw_data            JSONB        NOT NULL DEFAULT '{}',
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_account_summary_date ON account_daily_summary(summary_date DESC);

-- ============================================================
-- DECISION REPORTS
-- ============================================================

CREATE TABLE IF NOT EXISTS decision_reports (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    n_actions           INTEGER      NOT NULL DEFAULT 0,
    top_zona            VARCHAR(128),
    top_audience        VARCHAR(64),
    budget_rec          NUMERIC(10,2),
    reasoning           TEXT,
    actions_json        JSONB        NOT NULL DEFAULT '[]',
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_decision_reports_created ON decision_reports(created_at DESC);

-- ============================================================
-- AUDIENCE SEGMENTS
-- ============================================================

CREATE TABLE IF NOT EXISTS audience_segments (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name                VARCHAR(255) NOT NULL,
    audience_type       VARCHAR(64)  NOT NULL,
    zona                VARCHAR(128),
    meta_audience_id    VARCHAR(64),
    meta_audience_size  INTEGER,
    description         TEXT,
    targeting_spec      JSONB        NOT NULL DEFAULT '{}',
    is_active           BOOLEAN      NOT NULL DEFAULT TRUE,
    last_synced_at      TIMESTAMPTZ,
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audience_segments_type   ON audience_segments(audience_type);
CREATE INDEX idx_audience_segments_active ON audience_segments(is_active) WHERE is_active = TRUE;

-- ============================================================
-- TRIGGERS: aggiornamento updated_at automatico
-- ============================================================

CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER campaigns_updated_at     BEFORE UPDATE ON campaigns     FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER landings_updated_at      BEFORE UPDATE ON landing_pages FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER leads_updated_at         BEFORE UPDATE ON leads         FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER audiences_updated_at     BEFORE UPDATE ON audience_segments FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- VIEWS UTILI
-- ============================================================

-- Performance campagne (ultimi 30 giorni)
CREATE OR REPLACE VIEW v_campaign_performance_30d AS
SELECT
    c.id,
    c.name,
    c.zona,
    c.audience_type,
    c.offer_type,
    c.status,
    c.daily_budget_eur,
    SUM(m.spend_eur)                                             AS total_spend_eur,
    SUM(m.impressions)                                           AS total_impressions,
    SUM(m.clicks)                                                AS total_clicks,
    SUM(m.leads)                                                 AS total_leads,
    AVG(m.ctr)                                                   AS avg_ctr,
    AVG(m.cpm)                                                   AS avg_cpm,
    AVG(m.frequency)                                             AS avg_frequency,
    CASE WHEN SUM(m.leads) > 0
         THEN ROUND(SUM(m.spend_eur) / SUM(m.leads), 2)
         ELSE NULL
    END                                                          AS cost_per_lead,
    COUNT(DISTINCT m.snapshot_date)                              AS days_active
FROM campaigns c
JOIN campaign_metrics m ON c.id = m.campaign_id
WHERE m.snapshot_date >= NOW() - INTERVAL '30 days'
GROUP BY c.id, c.name, c.zona, c.audience_type, c.offer_type, c.status, c.daily_budget_eur
ORDER BY cost_per_lead ASC NULLS LAST;

-- Lead per zona e campagna
CREATE OR REPLACE VIEW v_leads_by_zona AS
SELECT
    l.property_zona                         AS zona,
    COUNT(*)                                AS total_leads,
    AVG(l.lead_score)                       AS avg_score,
    COUNT(*) FILTER (WHERE l.status = 'qualified')      AS qualified,
    COUNT(*) FILTER (WHERE l.status = 'appointment_set') AS appointments,
    COUNT(*) FILTER (WHERE l.status = 'mandate_signed')  AS mandates,
    DATE_TRUNC('week', l.created_at)        AS week
FROM leads l
GROUP BY l.property_zona, DATE_TRUNC('week', l.created_at)
ORDER BY week DESC, total_leads DESC;

-- Funnel landing page
CREATE OR REPLACE VIEW v_landing_funnel AS
SELECT
    lp.id,
    lp.slug,
    lp.zona,
    lp.offer_type,
    lp.url,
    lp.pageviews,
    lp.form_starts,
    lp.form_submissions,
    ROUND(lp.conversion_rate * 100, 2)      AS conversion_rate_pct,
    ROUND(
        CASE WHEN lp.pageviews > 0
             THEN lp.form_starts::NUMERIC / lp.pageviews * 100
             ELSE 0 END, 2
    )                                       AS form_start_rate_pct
FROM landing_pages lp
WHERE lp.is_active = TRUE
ORDER BY lp.conversion_rate DESC;
