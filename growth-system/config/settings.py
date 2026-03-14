"""
Configurazione centralizzata con Pydantic Settings.
Carica automaticamente da .env o variabili d'ambiente.
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from enum import Enum


class Environment(str, Enum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class OperationMode(str, Enum):
    SUGGEST = "suggest"
    AUTO = "auto"


class Settings(BaseSettings):
    # --- Database ---
    DATABASE_URL: str = Field(..., description="PostgreSQL connection string")
    DB_ECHO: bool = False

    # --- AI ---
    ANTHROPIC_API_KEY: str = Field(..., description="Anthropic API key")
    ANTHROPIC_MODEL: str = "claude-opus-4-6"

    # --- Meta Ads ---
    META_APP_ID: str = ""
    META_APP_SECRET: str = ""
    META_ACCESS_TOKEN: str = ""
    META_AD_ACCOUNT_ID: str = ""
    META_PIXEL_ID: str = ""
    META_PAGE_ID: str = ""
    META_AD_LIBRARY_COUNTRY: str = "IT"
    META_AD_LIBRARY_CATEGORY: str = "HOUSING"

    # --- Replit ---
    REPLIT_API_TOKEN: str = ""
    REPLIT_TEAM_OR_USER: str = ""
    REPLIT_BASE_URL: str = "https://your-landing.replit.app"

    # --- CRM ---
    HUBSPOT_API_KEY: str = ""
    PIPEDRIVE_API_KEY: str = ""
    PIPEDRIVE_DOMAIN: str = ""
    CRM_WEBHOOK_URL: str = ""
    CRM_WEBHOOK_SECRET: str = ""

    # --- Notifications ---
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    NOTIFICATION_EMAIL: str = ""
    SLACK_WEBHOOK_URL: str = ""
    SLACK_CHANNEL: str = "#growth-alerts"

    # --- System ---
    ENVIRONMENT: Environment = Environment.DEVELOPMENT
    OPERATION_MODE: OperationMode = OperationMode.SUGGEST
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "change-me-to-a-secure-32char-key"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # --- Scheduler ---
    SCHEDULER_INTERVAL_MINUTES: int = 60
    ANALYTICS_PULL_INTERVAL_MINUTES: int = 30
    COMPETITOR_SCAN_INTERVAL_HOURS: int = 24

    # --- Auto-optimization thresholds ---
    AUTO_PAUSE_CTR_THRESHOLD: float = 0.5
    AUTO_PAUSE_CPL_MULTIPLIER: float = 2.0
    AUTO_BUDGET_INCREASE_MAX_PCT: float = 20.0
    AUTO_BUDGET_INCREASE_MIN_LEADS: int = 5
    AUTO_MIN_IMPRESSIONS_TO_ACT: int = 1000

    # --- Signal scanning ---
    SIGNAL_SCAN_INTERVAL_HOURS: int = 48
    SIGNAL_MIN_PROBABILITY_ALERT: float = 0.7
    SCRAPING_DELAY_SECONDS: float = 3.0
    SCRAPING_USER_AGENT: str = "Mozilla/5.0 (compatible; GrowthBot/1.0)"

    # --- Rate limiting ---
    API_RATE_LIMIT_PER_MINUTE: int = 60

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == Environment.PRODUCTION

    @property
    def is_auto_mode(self) -> bool:
        return self.OPERATION_MODE == OperationMode.AUTO

    @property
    def meta_configured(self) -> bool:
        return bool(self.META_ACCESS_TOKEN and self.META_AD_ACCOUNT_ID)

    @property
    def replit_configured(self) -> bool:
        return bool(self.REPLIT_API_TOKEN and self.REPLIT_TEAM_OR_USER)


settings = Settings()
