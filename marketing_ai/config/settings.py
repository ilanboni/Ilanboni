"""
Configurazione centrale del sistema — tutte le variabili d'ambiente.
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # ── Database ──────────────────────────────────────────────────
    DATABASE_URL: str                          # postgresql://user:pass@host:5432/db
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None

    # ── Meta / Facebook Ads ──────────────────────────────────────
    META_APP_ID: str
    META_APP_SECRET: str
    META_ACCESS_TOKEN: str
    META_AD_ACCOUNT_ID: str                    # act_XXXXXXXXX
    META_PIXEL_ID: str
    META_API_VERSION: str = "v19.0"

    # ── Claude / Anthropic ───────────────────────────────────────
    ANTHROPIC_API_KEY: str
    CLAUDE_MODEL: str = "claude-sonnet-4-6"

    # ── Replit (deploy landing pages) ────────────────────────────
    REPLIT_API_TOKEN: Optional[str] = None
    REPLIT_BASE_URL: str = "https://api.replit.com/v0"

    # ── Notifiche ────────────────────────────────────────────────
    ULTRAMSG_INSTANCE_ID: Optional[str] = None
    ULTRAMSG_TOKEN: Optional[str] = None
    NOTIFICATION_WHATSAPP_NUMBER: Optional[str] = None
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASS: Optional[str] = None
    NOTIFICATION_EMAIL: Optional[str] = None

    # ── Agenzia ──────────────────────────────────────────────────
    AGENCY_NAME: str = "Agenzia Immobiliare Milano"
    AGENCY_PHONE: str = ""
    AGENCY_EMAIL: str = ""
    AGENCY_WEBSITE: str = ""
    DEFAULT_CITY: str = "Milano"
    DEFAULT_CURRENCY: str = "EUR"

    # ── Budget defaults ──────────────────────────────────────────
    DEFAULT_DAILY_BUDGET_EUR: float = 20.0
    MAX_DAILY_BUDGET_EUR: float = 200.0
    MIN_DAILY_BUDGET_EUR: float = 5.0

    # ── Scheduler ────────────────────────────────────────────────
    ANALYTICS_COLLECT_INTERVAL_MINUTES: int = 60
    COMPETITOR_SCAN_INTERVAL_HOURS: int = 24
    SIGNAL_SCAN_INTERVAL_HOURS: int = 168       # settimanale
    DECISION_ENGINE_INTERVAL_MINUTES: int = 90
    REPORT_DAILY_HOUR: int = 8                  # ore 08:00

    # ── Experiment settings ───────────────────────────────────────
    AB_TEST_MIN_IMPRESSIONS: int = 1000
    AB_TEST_SIGNIFICANCE_THRESHOLD: float = 0.95
    AB_TEST_MIN_DURATION_DAYS: int = 3

    # ── Logging ──────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
