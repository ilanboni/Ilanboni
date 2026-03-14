"""
Database models – SQLAlchemy ORM
Sistema Growth Marketing Immobiliare Milano
"""
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, Enum as SAEnum, Index
)
from sqlalchemy.orm import relationship, declarative_base
import enum
import uuid

Base = declarative_base()


def gen_uuid():
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# ENUMERATIONS
# ---------------------------------------------------------------------------

class LeadStatus(str, enum.Enum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    APPOINTMENT = "appointment"
    CLOSED = "closed"
    DISQUALIFIED = "disqualified"

class LeadQuality(str, enum.Enum):
    HOT = "hot"
    WARM = "warm"
    COLD = "cold"
    UNKNOWN = "unknown"

class SellerSegment(str, enum.Enum):
    FAST_SELLER = "fast_seller"
    MAX_PRICE = "max_price"
    HEIR = "heir"
    SEPARATION = "separation"
    VACANT_PROPERTY = "vacant_property"
    OLD_LISTING = "old_listing"
    FAILED_SALE = "failed_sale"
    RENOVATION = "renovation"
    INVESTOR = "investor"
    DISSATISFIED = "dissatisfied"
    UNKNOWN = "unknown"

class ExperimentStatus(str, enum.Enum):
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    CONCLUDED = "concluded"

class SignalReliability(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class OperationMode(str, enum.Enum):
    SUGGEST = "suggest"
    AUTO = "auto"

class AdFormat(str, enum.Enum):
    SINGLE_IMAGE = "single_image"
    CAROUSEL = "carousel"
    VIDEO = "video"
    STORY = "story"
    REELS = "reels"


# ---------------------------------------------------------------------------
# CORE: LEAD
# ---------------------------------------------------------------------------

class Lead(Base):
    __tablename__ = "leads"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Contact
    name = Column(String(200))
    email = Column(String(200))
    phone = Column(String(50))

    # Attribution
    campaign_id = Column(String, ForeignKey("campaigns.id"), nullable=True)
    adset_id = Column(String(200))
    ad_id = Column(String(200))
    landing_variant_id = Column(String, ForeignKey("landing_variants.id"), nullable=True)
    form_variant = Column(String(100))

    # UTM
    utm_source = Column(String(100))
    utm_medium = Column(String(100))
    utm_campaign = Column(String(200))
    utm_content = Column(String(200))
    utm_term = Column(String(200))

    # Context
    quartiere = Column(String(100))
    macro_zona = Column(String(100))
    seller_segment = Column(SAEnum(SellerSegment), default=SellerSegment.UNKNOWN)
    offer_id = Column(String, ForeignKey("offers.id"), nullable=True)

    # Signal-based
    signal_source = Column(String(200))
    is_signal_derived = Column(Boolean, default=False)

    # Scoring
    lead_score = Column(Float, default=0.0)
    status = Column(SAEnum(LeadStatus), default=LeadStatus.NEW)
    quality = Column(SAEnum(LeadQuality), default=LeadQuality.UNKNOWN)

    # CRM
    crm_id = Column(String(200))
    crm_synced_at = Column(DateTime)
    webhook_sent_at = Column(DateTime)

    # Extra
    notes = Column(Text)
    raw_form_data = Column(JSON)

    # Relationships
    campaign = relationship("Campaign", back_populates="leads")
    landing_variant = relationship("LandingVariant", back_populates="leads")
    offer = relationship("Offer", back_populates="leads")

    __table_args__ = (
        Index("ix_leads_created_at", "created_at"),
        Index("ix_leads_seller_segment", "seller_segment"),
        Index("ix_leads_quartiere", "quartiere"),
        Index("ix_leads_status", "status"),
    )


# ---------------------------------------------------------------------------
# CAMPAIGNS & ADS
# ---------------------------------------------------------------------------

class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    name = Column(String(300), nullable=False)
    meta_campaign_id = Column(String(200))  # Facebook Campaign ID

    objective = Column(String(100))  # LEAD_GENERATION, CONVERSIONS, etc.
    status = Column(String(50), default="active")  # active, paused, archived

    quartiere = Column(String(100))
    macro_zona = Column(String(100))
    seller_segment = Column(SAEnum(SellerSegment))
    offer_id = Column(String, ForeignKey("offers.id"), nullable=True)

    # Budget
    daily_budget = Column(Float)
    lifetime_budget = Column(Float)
    total_spent = Column(Float, default=0.0)

    # Hypothesis
    strategic_hypothesis = Column(Text)
    creative_angle = Column(String(200))
    target_description = Column(Text)

    # Performance snapshot
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    leads_count = Column(Integer, default=0)
    ctr = Column(Float)
    cpc = Column(Float)
    cpm = Column(Float)
    cpl = Column(Float)
    conversion_rate = Column(Float)

    # Relationships
    adsets = relationship("AdSet", back_populates="campaign")
    ads = relationship("Ad", back_populates="campaign")
    leads = relationship("Lead", back_populates="campaign")
    offer = relationship("Offer")

    __table_args__ = (Index("ix_campaigns_status", "status"),)


class AdSet(Base):
    __tablename__ = "adsets"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    campaign_id = Column(String, ForeignKey("campaigns.id"), nullable=False)
    meta_adset_id = Column(String(200))
    name = Column(String(300))
    status = Column(String(50), default="active")

    # Targeting
    geo_targeting = Column(JSON)      # {"cities": ["Milano"], "quartieri": ["Brera"]}
    interest_targeting = Column(JSON)
    lookalike_source = Column(String(200))
    custom_audience_id = Column(String(200))
    broad_targeting = Column(Boolean, default=False)

    daily_budget = Column(Float)
    bid_strategy = Column(String(100))
    optimization_goal = Column(String(100))

    # Performance
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    leads_count = Column(Integer, default=0)
    ctr = Column(Float)
    cpl = Column(Float)

    campaign = relationship("Campaign", back_populates="adsets")
    ads = relationship("Ad", back_populates="adset")


class Ad(Base):
    __tablename__ = "ads"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    campaign_id = Column(String, ForeignKey("campaigns.id"), nullable=False)
    adset_id = Column(String, ForeignKey("adsets.id"), nullable=True)
    meta_ad_id = Column(String(200))
    name = Column(String(300))
    status = Column(String(50), default="active")

    # Creative
    format = Column(SAEnum(AdFormat), default=AdFormat.SINGLE_IMAGE)
    hook = Column(Text)
    primary_text = Column(Text)
    headline = Column(String(500))
    description = Column(Text)
    cta_text = Column(String(100))
    creative_angle = Column(String(200))
    image_url = Column(String(500))
    video_url = Column(String(500))

    # Context
    quartiere = Column(String(100))
    seller_segment = Column(SAEnum(SellerSegment))
    offer_id = Column(String, ForeignKey("offers.id"), nullable=True)

    # Pre-launch scoring
    predicted_score = Column(Float)
    hook_strength_score = Column(Float)
    promise_clarity_score = Column(Float)
    policy_compliant = Column(Boolean, default=True)

    # Performance
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    leads_count = Column(Integer, default=0)
    ctr = Column(Float)
    cpc = Column(Float)
    cpl = Column(Float)

    # Generated by
    generated_by_pattern_id = Column(String, ForeignKey("winning_patterns.id"), nullable=True)

    campaign = relationship("Campaign", back_populates="ads")
    adset = relationship("AdSet", back_populates="ads")
    offer = relationship("Offer")
    pattern = relationship("WinningPattern")

    __table_args__ = (Index("ix_ads_ctr", "ctr"),)


# ---------------------------------------------------------------------------
# LANDING PAGES
# ---------------------------------------------------------------------------

class LandingPage(Base):
    __tablename__ = "landing_pages"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    name = Column(String(300))
    slug = Column(String(200), unique=True)
    replit_url = Column(String(500))
    status = Column(String(50), default="active")

    # Context
    quartiere = Column(String(100))
    seller_segment = Column(SAEnum(SellerSegment))
    offer_id = Column(String, ForeignKey("offers.id"), nullable=True)
    creative_angle = Column(String(200))  # valutazione, svendita, velocità

    # Content
    headline = Column(String(500))
    subheadline = Column(Text)
    hero_promise = Column(Text)
    problem_section = Column(Text)
    solution_section = Column(Text)
    social_proof = Column(JSON)
    faq = Column(JSON)
    cta_text = Column(String(200))
    form_fields = Column(JSON)

    # Performance
    visits = Column(Integer, default=0)
    form_starts = Column(Integer, default=0)
    form_submits = Column(Integer, default=0)
    conversion_rate = Column(Float)

    offer = relationship("Offer")
    variants = relationship("LandingVariant", back_populates="landing_page")


class LandingVariant(Base):
    __tablename__ = "landing_variants"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)

    landing_page_id = Column(String, ForeignKey("landing_pages.id"), nullable=False)
    variant_label = Column(String(10))  # A, B, C...
    name = Column(String(300))
    status = Column(String(50), default="active")

    # What's different
    changed_element = Column(String(200))   # headline, cta, form_fields, section_order
    change_description = Column(Text)
    hypothesis = Column(Text)

    # Content overrides (null = use parent)
    headline_override = Column(String(500))
    cta_override = Column(String(200))
    form_fields_override = Column(JSON)
    hero_override = Column(Text)

    # Performance
    visits = Column(Integer, default=0)
    form_submits = Column(Integer, default=0)
    conversion_rate = Column(Float)

    landing_page = relationship("LandingPage", back_populates="variants")
    leads = relationship("Lead", back_populates="landing_variant")
    experiment_variants = relationship("ExperimentVariant", back_populates="landing_variant")


# ---------------------------------------------------------------------------
# OFFERS & LEAD MAGNETS
# ---------------------------------------------------------------------------

class Offer(Base):
    __tablename__ = "offers"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    name = Column(String(300))
    type = Column(String(100))  # valutazione, report, consulenza, guida, checklist
    title = Column(String(400))
    main_promise = Column(Text)
    perceived_value = Column(String(200))
    content_outline = Column(JSON)
    cta_text = Column(String(200))
    status = Column(String(50), default="active")

    seller_segment = Column(SAEnum(SellerSegment))
    quartiere = Column(String(100))

    # Performance
    leads_count = Column(Integer, default=0)
    conversion_rate = Column(Float)

    leads = relationship("Lead", back_populates="offer")


# ---------------------------------------------------------------------------
# EXPERIMENTS (A/B TESTS)
# ---------------------------------------------------------------------------

class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime)
    concluded_at = Column(DateTime)

    name = Column(String(300))
    description = Column(Text)
    hypothesis = Column(Text, nullable=False)
    status = Column(SAEnum(ExperimentStatus), default=ExperimentStatus.DRAFT)

    element_type = Column(String(100))  # headline, cta, ad_copy, form, landing
    metric_target = Column(String(100))  # conversion_rate, cpl, ctr
    min_sample_size = Column(Integer, default=100)
    confidence_threshold = Column(Float, default=0.95)

    winner_variant_id = Column(String, nullable=True)
    conclusion_notes = Column(Text)

    variants = relationship("ExperimentVariant", back_populates="experiment")


class ExperimentVariant(Base):
    __tablename__ = "experiment_variants"

    id = Column(String, primary_key=True, default=gen_uuid)
    experiment_id = Column(String, ForeignKey("experiments.id"), nullable=False)
    landing_variant_id = Column(String, ForeignKey("landing_variants.id"), nullable=True)

    label = Column(String(10))  # A, B
    description = Column(Text)
    is_control = Column(Boolean, default=False)

    # Results
    impressions = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    conversion_rate = Column(Float)
    is_winner = Column(Boolean, default=False)

    experiment = relationship("Experiment", back_populates="variants")
    landing_variant = relationship("LandingVariant", back_populates="experiment_variants")


# ---------------------------------------------------------------------------
# IMMINENT SALE SIGNALS
# ---------------------------------------------------------------------------

class SaleSignal(Base):
    __tablename__ = "sale_signals"

    id = Column(String, primary_key=True, default=gen_uuid)
    detected_at = Column(DateTime, default=datetime.utcnow)

    # Property
    property_address = Column(String(500))
    property_type = Column(String(100))
    quartiere = Column(String(100))
    macro_zona = Column(String(100))

    # Signal
    signal_type = Column(String(100), nullable=False)
    # vacant_property, old_listing, failed_sale, inheritance, separation,
    # relocation, renovation_needed, low_yield, agency_switching,
    # demand_drop, liquidity_need, public_record

    source = Column(String(200), nullable=False)  # where was it found
    source_url = Column(String(1000))
    raw_data = Column(JSON)

    reliability = Column(SAEnum(SignalReliability), default=SignalReliability.MEDIUM)
    probability_score = Column(Float, default=0.5)  # 0-1
    urgency_score = Column(Float, default=0.5)       # 0-1: how soon they'll sell

    is_active = Column(Boolean, default=True)
    contacted = Column(Boolean, default=False)
    lead_id = Column(String, ForeignKey("leads.id"), nullable=True)

    notes = Column(Text)

    __table_args__ = (
        Index("ix_signals_probability", "probability_score"),
        Index("ix_signals_quartiere", "quartiere"),
    )


# ---------------------------------------------------------------------------
# COMPETITOR ADS
# ---------------------------------------------------------------------------

class CompetitorAd(Base):
    __tablename__ = "competitor_ads"

    id = Column(String, primary_key=True, default=gen_uuid)
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    last_seen_at = Column(DateTime, default=datetime.utcnow)

    competitor_name = Column(String(300))
    advertiser_page = Column(String(300))
    meta_ad_id = Column(String(200))

    # Creative
    format = Column(SAEnum(AdFormat))
    copy_text = Column(Text)
    headline = Column(String(500))
    cta = Column(String(200))
    image_url = Column(String(1000))
    video_url = Column(String(1000))

    # Analysis
    hook = Column(Text)
    main_promise = Column(Text)
    creative_angle = Column(String(300))
    quartiere = Column(String(100))
    seller_segment = Column(SAEnum(SellerSegment))

    # Probability assessment
    is_probably_winner = Column(Boolean, default=False)
    active_days = Column(Integer, default=0)
    variant_count = Column(Integer, default=1)
    winner_signals = Column(JSON)  # list of reasons why it's probably winning

    notes = Column(Text)

    patterns = relationship("WinningPattern", secondary="competitor_ad_patterns", back_populates="source_ads")


class WinningPattern(Base):
    __tablename__ = "winning_patterns"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    pattern_type = Column(String(100))
    # hook_type, promise_type, narrative_structure, cta_type, offer_type

    name = Column(String(300))
    description = Column(Text)
    example = Column(Text)

    seller_segment = Column(SAEnum(SellerSegment))
    quartiere = Column(String(100))

    frequency_count = Column(Integer, default=1)
    avg_active_days = Column(Float)
    is_internal = Column(Boolean, default=False)  # from our own campaigns

    # Generated ideas
    generated_copies = Column(JSON)
    generated_hooks = Column(JSON)
    generated_scripts = Column(JSON)

    source_ads = relationship("CompetitorAd", secondary="competitor_ad_patterns", back_populates="patterns")


# Association table
from sqlalchemy import Table
competitor_ad_patterns = Table(
    "competitor_ad_patterns",
    Base.metadata,
    Column("competitor_ad_id", String, ForeignKey("competitor_ads.id")),
    Column("pattern_id", String, ForeignKey("winning_patterns.id")),
)


# ---------------------------------------------------------------------------
# ANALYTICS & PERFORMANCE
# ---------------------------------------------------------------------------

class PerformanceSnapshot(Base):
    __tablename__ = "performance_snapshots"

    id = Column(String, primary_key=True, default=gen_uuid)
    snapshot_at = Column(DateTime, default=datetime.utcnow)
    period = Column(String(50))  # hourly, daily, weekly

    entity_type = Column(String(50))  # campaign, adset, ad, landing
    entity_id = Column(String)

    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    leads = Column(Integer, default=0)
    spend = Column(Float, default=0.0)

    ctr = Column(Float)
    cpc = Column(Float)
    cpm = Column(Float)
    cpl = Column(Float)
    conversion_rate = Column(Float)

    # Contextual
    hour_of_day = Column(Integer)
    day_of_week = Column(Integer)
    quartiere = Column(String(100))

    __table_args__ = (
        Index("ix_perf_entity", "entity_type", "entity_id"),
        Index("ix_perf_snapshot_at", "snapshot_at"),
    )


class TimePattern(Base):
    """Best-performing hours/days per quartiere or segment."""
    __tablename__ = "time_patterns"

    id = Column(String, primary_key=True, default=gen_uuid)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    entity_type = Column(String(50))
    quartiere = Column(String(100))
    seller_segment = Column(SAEnum(SellerSegment))

    best_hours = Column(JSON)       # [{"hour": 19, "avg_ctr": 3.2}, ...]
    best_days = Column(JSON)        # [{"day": 6, "avg_ctr": 2.9}, ...]
    worst_hours = Column(JSON)
    sample_size = Column(Integer)


# ---------------------------------------------------------------------------
# DECISION ENGINE & AUDIT
# ---------------------------------------------------------------------------

class DecisionLog(Base):
    __tablename__ = "decision_logs"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)

    mode = Column(SAEnum(OperationMode), nullable=False)
    action_type = Column(String(100))
    # pause_ad, increase_budget, create_variant, update_headline,
    # launch_campaign, update_targeting, create_landing, send_suggestion

    entity_type = Column(String(50))
    entity_id = Column(String)
    entity_name = Column(String(300))

    hypothesis = Column(Text)
    reasoning = Column(Text)

    old_value = Column(JSON)
    new_value = Column(JSON)

    applied = Column(Boolean, default=False)
    applied_at = Column(DateTime)
    reverted = Column(Boolean, default=False)
    reverted_at = Column(DateTime)
    revert_reason = Column(Text)

    triggered_by = Column(String(100))  # scheduler, manual, webhook

    __table_args__ = (Index("ix_decision_created", "created_at"),)


class AuditTrail(Base):
    __tablename__ = "audit_trail"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = Column(String(200), default="system")
    action = Column(String(200), nullable=False)
    resource_type = Column(String(100))
    resource_id = Column(String)
    resource_name = Column(String(300))

    details = Column(JSON)
    ip_address = Column(String(50))
    session_id = Column(String(200))

    __table_args__ = (Index("ix_audit_created", "created_at"),)


# ---------------------------------------------------------------------------
# AUDIENCES
# ---------------------------------------------------------------------------

class Audience(Base):
    __tablename__ = "audiences"

    id = Column(String, primary_key=True, default=gen_uuid)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    name = Column(String(300))
    meta_audience_id = Column(String(200))
    audience_type = Column(String(100))
    # custom, lookalike, saved, retargeting

    source_description = Column(Text)
    geo = Column(JSON)
    interests = Column(JSON)
    demographics = Column(JSON)
    size_estimate = Column(Integer)

    status = Column(String(50), default="active")
    hypothesis = Column(Text)

    # Performance
    campaigns_used = Column(Integer, default=0)
    avg_cpl = Column(Float)
    avg_lead_quality_score = Column(Float)
