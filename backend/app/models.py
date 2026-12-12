"""SQLAlchemy ORM models — the single source of truth for the database schema (TSD §5)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.constants import (
    AlertStatus,
    Band,
    Criticality,
    EntityType,
    EventType,
    RecommendedAction,
    RelationType,
    ReviewAction,
    ShipmentStatus,
    Source,
    TransportMode,
)
from app.db import Base


def _in(column: str, values: type[Any]) -> str:
    quoted = ", ".join(f"'{v.value}'" for v in values)
    return f"{column} IN ({quoted})"


REVIEWER_PERSONAS = "'planner', 'analyst', 'risk_manager'"


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        CheckConstraint("tier BETWEEN 1 AND 3", name="ck_suppliers_tier"),
        CheckConstraint(_in("criticality", Criticality), name="ck_suppliers_criticality"),
        CheckConstraint("baseline_lead_time_days > 0", name="ck_suppliers_lead_time"),
        CheckConstraint(_in("source", Source), name="ck_suppliers_source"),
        Index("ix_suppliers_tier", "tier"),
        Index("ix_suppliers_region", "region"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    tier: Mapped[int] = mapped_column(Integer)
    country: Mapped[str] = mapped_column(String(60))
    region: Mapped[str] = mapped_column(String(8))
    category: Mapped[str] = mapped_column(String(60))
    criticality: Mapped[str] = mapped_column(String(10))
    baseline_lead_time_days: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(20))
    is_synthetic: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime)


class ImportBatch(Base):
    __tablename__ = "import_batches"
    __table_args__ = (
        CheckConstraint("status IN ('completed', 'rejected')", name="ck_import_status"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    filename: Mapped[str] = mapped_column(String(120))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime)
    actor: Mapped[str] = mapped_column(String(20))
    dry_run: Mapped[bool] = mapped_column(Boolean)
    status: Mapped[str] = mapped_column(String(12))
    total_rows: Mapped[int] = mapped_column(Integer)
    accepted_rows: Mapped[int] = mapped_column(Integer)
    rejected_rows: Mapped[int] = mapped_column(Integer)
    errors: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    rescored: Mapped[bool] = mapped_column(Boolean, default=False)


class Shipment(Base):
    __tablename__ = "shipments"
    __table_args__ = (
        CheckConstraint(_in("transport_mode", TransportMode), name="ck_shipments_mode"),
        CheckConstraint(_in("status", ShipmentStatus), name="ck_shipments_status"),
        CheckConstraint("expected_date >= order_date", name="ck_shipments_expected"),
        CheckConstraint(
            "actual_date IS NULL OR actual_date >= order_date", name="ck_shipments_actual"
        ),
        CheckConstraint(
            "(status = 'delivered' AND actual_date IS NOT NULL) OR "
            "(status != 'delivered' AND actual_date IS NULL)",
            name="ck_shipments_actual_status",
        ),
        CheckConstraint("quantity > 0", name="ck_shipments_quantity"),
        CheckConstraint(_in("source", Source), name="ck_shipments_source"),
        Index("ix_shipments_supplier_id", "supplier_id"),
        Index("ix_shipments_status", "status"),
        Index("ix_shipments_order_date", "order_date"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"))
    origin_region: Mapped[str] = mapped_column(String(8))
    destination: Mapped[str] = mapped_column(String(80))
    product_category: Mapped[str] = mapped_column(String(60))
    transport_mode: Mapped[str] = mapped_column(String(10))
    order_date: Mapped[date] = mapped_column(Date)
    expected_date: Mapped[date] = mapped_column(Date)
    actual_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(12))
    quantity: Mapped[int] = mapped_column(Integer)
    is_cold_chain: Mapped[bool] = mapped_column(Boolean)
    source: Mapped[str] = mapped_column(String(20))
    is_synthetic: Mapped[bool] = mapped_column(Boolean)
    import_batch_id: Mapped[str | None] = mapped_column(
        ForeignKey("import_batches.id"), nullable=True
    )


class Observation(Base):
    __tablename__ = "observations"
    __table_args__ = (
        CheckConstraint("metric IN ('temperature_c')", name="ck_observations_metric"),
        CheckConstraint(_in("source", Source), name="ck_observations_source"),
        Index("ix_observations_shipment_time", "shipment_id", "observed_at"),
        Index("ix_observations_supplier", "supplier_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shipment_id: Mapped[str | None] = mapped_column(ForeignKey("shipments.id"), nullable=True)
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"))
    observed_at: Mapped[datetime] = mapped_column(DateTime)
    metric: Mapped[str] = mapped_column(String(20))
    value: Mapped[float] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(20))
    is_synthetic: Mapped[bool] = mapped_column(Boolean)


class ExternalEvent(Base):
    __tablename__ = "external_events"
    __table_args__ = (
        CheckConstraint(_in("event_type", EventType), name="ck_events_type"),
        CheckConstraint("severity BETWEEN 1 AND 5", name="ck_events_severity"),
        CheckConstraint("end_date IS NULL OR end_date >= event_date", name="ck_events_end"),
        CheckConstraint(
            "source IN ('fixture', 'live_weather', 'dataset_pack')", name="ck_events_source"
        ),
        Index("ix_events_region_date", "region", "event_date"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    event_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    region: Mapped[str] = mapped_column(String(8))
    event_type: Mapped[str] = mapped_column(String(20))
    severity: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(String(1000))
    source_label: Mapped[str] = mapped_column(String(120))
    source: Mapped[str] = mapped_column(String(20))
    is_synthetic: Mapped[bool] = mapped_column(Boolean)
    fetched_at: Mapped[datetime] = mapped_column(DateTime)


class SupplierRelationship(Base):
    __tablename__ = "supplier_relationships"
    __table_args__ = (
        UniqueConstraint("source_supplier_id", "target_supplier_id", name="uq_relationship"),
        CheckConstraint("source_supplier_id != target_supplier_id", name="ck_rel_no_self"),
        CheckConstraint("weight > 0 AND weight <= 1", name="ck_rel_weight"),
        CheckConstraint(_in("relation_type", RelationType), name="ck_rel_type"),
        CheckConstraint(_in("source", Source), name="ck_rel_source"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"))
    target_supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"))
    relation_type: Mapped[str] = mapped_column(String(24))
    weight: Mapped[float] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(20))
    is_synthetic: Mapped[bool] = mapped_column(Boolean)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    __table_args__ = (
        CheckConstraint(_in("entity_type", EntityType), name="ck_ra_entity"),
        CheckConstraint("probability >= 0 AND probability <= 1", name="ck_ra_probability"),
        CheckConstraint("risk_index >= 0 AND risk_index <= 100", name="ck_ra_index"),
        CheckConstraint(_in("band", Band), name="ck_ra_band"),
        CheckConstraint(_in("recommended_action", RecommendedAction), name="ck_ra_action"),
        Index("ix_ra_entity_current", "entity_type", "entity_id", "is_current"),
        Index("ix_ra_band", "band"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(10))
    entity_id: Mapped[str] = mapped_column(String(32))
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"))
    assessed_at: Mapped[datetime] = mapped_column(DateTime)
    as_of_date: Mapped[date] = mapped_column(Date)
    horizon_days: Mapped[int] = mapped_column(Integer)
    horizon_label: Mapped[str] = mapped_column(String(80))
    probability: Mapped[float] = mapped_column(Float)
    risk_index: Mapped[float] = mapped_column(Float)
    band: Mapped[str] = mapped_column(String(10))
    recommended_action: Mapped[str] = mapped_column(String(10))
    model_version: Mapped[str] = mapped_column(String(40))
    components: Mapped[dict[str, Any]] = mapped_column(JSON)
    factors: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    evidence: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    is_current: Mapped[bool] = mapped_column(Boolean)


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        CheckConstraint(_in("entity_type", EntityType), name="ck_alerts_entity"),
        CheckConstraint(_in("band", Band), name="ck_alerts_band"),
        CheckConstraint(_in("recommended_action", RecommendedAction), name="ck_alerts_rec"),
        CheckConstraint(
            "action IS NULL OR " + _in("action", ReviewAction), name="ck_alerts_action"
        ),
        CheckConstraint(_in("status", AlertStatus), name="ck_alerts_status"),
        CheckConstraint(f"owner IS NULL OR owner IN ({REVIEWER_PERSONAS})", name="ck_alerts_owner"),
        Index(
            "uq_alerts_open_entity",
            "entity_type",
            "entity_id",
            unique=True,
            sqlite_where=text("status IN ('open', 'in_review')"),
            postgresql_where=text("status IN ('open', 'in_review')"),
        ),
        Index("ix_alerts_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(10))
    entity_id: Mapped[str] = mapped_column(String(32))
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"))
    assessment_id: Mapped[int] = mapped_column(ForeignKey("risk_assessments.id"))
    title: Mapped[str] = mapped_column(String(200))
    band: Mapped[str] = mapped_column(String(10))
    risk_index: Mapped[float] = mapped_column(Float)
    recommended_action: Mapped[str] = mapped_column(String(10))
    action: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[str] = mapped_column(String(12))
    owner: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)
    version: Mapped[int] = mapped_column(Integer, default=1)

    # The UPDATE carries "WHERE version = <loaded>"; a lost update raises StaleDataError (FR-015).
    __mapper_args__ = {  # noqa: RUF012 — SQLAlchemy declarative config, not mutable state
        "version_id_col": version,
        "version_id_generator": False,
    }


class AlertNote(Base):
    __tablename__ = "alert_notes"
    __table_args__ = (
        CheckConstraint("length(body) BETWEEN 1 AND 2000", name="ck_notes_body"),
        Index("ix_notes_alert", "alert_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id"))
    author: Mapped[str] = mapped_column(String(20))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (Index("ix_audit_entity", "entity_type", "entity_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime)
    actor: Mapped[str] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(60))
    entity_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(JSON)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    version: Mapped[str] = mapped_column(String(40), primary_key=True)
    model_type: Mapped[str] = mapped_column(String(40))
    trained_at: Mapped[datetime] = mapped_column(DateTime)
    seed: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean)
    artifact_path: Mapped[str] = mapped_column(String(300))
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSON)


class DatasetInfo(Base):
    """Which dataset is loaded: the synthetic seed or an external pack (provenance, DR-001)."""

    __tablename__ = "dataset_info"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120))
    source_label: Mapped[str] = mapped_column(String(200))
    license: Mapped[str] = mapped_column(String(120))
    is_synthetic: Mapped[bool] = mapped_column(Boolean)
    as_of_date: Mapped[date] = mapped_column(Date)
    delay_threshold_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    loaded_at: Mapped[datetime] = mapped_column(DateTime)
    counts: Mapped[dict[str, Any]] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(Boolean)


ALL_TABLES_DELETE_ORDER = (
    DatasetInfo,
    AuditEvent,
    AlertNote,
    Alert,
    RiskAssessment,
    ModelVersion,
    Observation,
    Shipment,
    ImportBatch,
    SupplierRelationship,
    ExternalEvent,
    Supplier,
)
