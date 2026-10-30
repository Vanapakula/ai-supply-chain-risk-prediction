"""Pydantic API models — the single source of truth for the HTTP contract (TSD §6)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

BandT = Literal["low", "medium", "high", "critical"]
RecActionT = Literal["monitor", "flag", "escalate", "mitigate"]
ReviewActionT = Literal["flag", "escalate", "mitigate"]
AlertStatusT = Literal["open", "in_review", "resolved", "dismissed"]
OwnerT = Literal["planner", "analyst", "risk_manager"]
EntityT = Literal["supplier", "shipment"]


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ErrorItem(APIModel):
    loc: list[str | int]
    msg: str
    type: str


class ErrorResponse(APIModel):
    detail: str
    code: str
    request_id: str
    errors: list[ErrorItem] | None = None
    current_version: int | None = None


class Health(APIModel):
    status: Literal["ok"]
    version: str


class Readiness(APIModel):
    ready: bool
    checks: dict[str, bool]


class PersonaInfo(APIModel):
    id: str
    label: str
    description: str


class SplitSlice(APIModel):
    start: str
    end: str
    rows: int
    positives: int


class SplitInfo(APIModel):
    method: str
    boundaries: list[str]
    train: SplitSlice
    validation: SplitSlice
    test: SplitSlice


class ModelSummary(APIModel):
    version: str
    model_type: str
    trained_at: datetime
    seed: int
    threshold: float
    features: list[str]
    split: SplitInfo
    calibrated: bool


class SignalStatus(APIModel):
    mode: Literal["fixture", "live"]
    provider: str
    status: Literal["healthy", "degraded"]
    fallback_active: bool
    simulated_outage: bool
    last_refresh_at: datetime | None
    last_error: str | None
    event_count: int


class DatasetInfoOut(APIModel):
    name: str
    source_label: str
    license: str
    is_synthetic: bool
    as_of_date: date
    delay_threshold_days: int | None
    loaded_at: datetime
    counts: dict[str, int]


class Meta(APIModel):
    app_name: str
    as_of_date: date
    data_mode: Literal["synthetic", "dataset_pack"]
    dataset: DatasetInfoOut | None
    disclaimer: str
    model: ModelSummary | None
    signals: SignalStatus
    personas: list[PersonaInfo]
    weights: dict[str, float]
    band_cutoffs: list[float]
    delay_threshold_days: int


class BandCounts(APIModel):
    low: int = 0
    medium: int = 0
    high: int = 0
    critical: int = 0


class Factor(APIModel):
    feature: str
    label: str
    display_value: str
    contribution: float
    direction: Literal["increases", "decreases"]


class Evidence(APIModel):
    kind: Literal["event", "anomaly", "upstream", "history"]
    ref_id: str
    summary: str
    occurred_at: str | None = None


class Components(APIModel):
    ml: float
    anomaly: float
    external: float
    network: float


class Assessment(APIModel):
    id: int
    entity_type: EntityT
    entity_id: str
    assessed_at: datetime
    as_of_date: date
    horizon_days: int
    horizon_label: str
    probability: float
    probability_note: str
    observed_late: bool
    risk_index: float
    band: BandT
    recommended_action: RecActionT
    model_version: str
    model_trained_at: datetime | None
    components: Components
    weights: dict[str, float]
    factors: list[Factor]
    evidence: list[Evidence]
    limitations: list[str]


class SupplierListItem(APIModel):
    id: str
    name: str
    tier: int
    region: str
    region_name: str
    country: str
    category: str
    criticality: str
    is_synthetic: bool
    on_time_rate_90d: float | None
    shipments_90d: int
    open_shipments: int
    risk_index: float | None
    band: BandT | None
    probability: float | None
    recommended_action: RecActionT | None
    open_alert_id: int | None


class SupplierPage(APIModel):
    items: list[SupplierListItem]
    total: int
    page: int
    page_size: int


class ShipmentListItem(APIModel):
    id: str
    supplier_id: str
    supplier_name: str
    origin_region: str
    destination: str
    product_category: str
    transport_mode: str
    order_date: date
    expected_date: date
    actual_date: date | None
    status: Literal["in_transit", "delivered", "cancelled"]
    delay_days: int | None
    is_delayed: bool | None
    is_overdue: bool
    is_cold_chain: bool
    quantity: int
    source: str
    is_synthetic: bool
    risk_index: float | None
    band: BandT | None
    probability: float | None


class ShipmentPage(APIModel):
    items: list[ShipmentListItem]
    total: int
    page: int
    page_size: int


class AlertListItem(APIModel):
    id: int
    entity_type: EntityT
    entity_id: str
    supplier_id: str
    supplier_name: str
    title: str
    band: BandT
    risk_index: float
    recommended_action: RecActionT
    action: ReviewActionT | None
    status: AlertStatusT
    owner: OwnerT | None
    created_at: datetime
    updated_at: datetime
    version: int


class AlertPage(APIModel):
    items: list[AlertListItem]
    total: int
    page: int
    page_size: int


class AnomalyOut(APIModel):
    id: str
    kind: Literal["temperature", "lead_time"]
    supplier_id: str
    shipment_id: str | None
    observed_at: datetime
    value: float
    expected_low: float | None
    expected_high: float | None
    score: float
    severity: float
    rule: str
    description: str


class ExternalEventOut(APIModel):
    id: str
    event_date: date
    end_date: date | None
    region: str
    region_name: str
    event_type: str
    severity: int
    title: str
    description: str
    source_label: str
    source: str
    is_synthetic: bool


class NetworkNeighbor(APIModel):
    id: str
    name: str
    tier: int
    band: BandT | None
    risk_index: float | None
    relation_type: str
    weight: float


class SupplierDetailInfo(SupplierListItem):
    baseline_lead_time_days: int


class SupplierDetail(APIModel):
    supplier: SupplierDetailInfo
    assessment: Assessment | None
    upstream: list[NetworkNeighbor]
    downstream: list[NetworkNeighbor]
    recent_shipments: list[ShipmentListItem]
    anomalies: list[AnomalyOut]
    events: list[ExternalEventOut]
    alerts: list[AlertListItem]


class TrendPoint(APIModel):
    week_start: date
    observed_mean_lead_time: float | None
    expected_lead_time: float | None
    delivered: int
    delay_rate: float | None


class ForecastPoint(APIModel):
    week_start: date
    forecast: float
    lower: float
    upper: float


class ForecastEval(APIModel):
    alpha: float
    holdout_weeks: int
    ses_mae: float
    naive_mae: float


class SupplierTrend(APIModel):
    supplier_id: str
    points: list[TrendPoint]
    forecast: list[ForecastPoint]
    evaluation: ForecastEval | None
    message: str | None


class ObservationOut(APIModel):
    observed_at: datetime
    metric: str
    value: float


class ShipmentDetail(APIModel):
    shipment: ShipmentListItem
    assessment: Assessment | None
    assessment_note: str | None
    observations: list[ObservationOut]
    anomalies: list[AnomalyOut]
    events: list[ExternalEventOut]
    alerts: list[AlertListItem]


class NoteOut(APIModel):
    id: int
    author: str
    body: str
    created_at: datetime


class AuditEventOut(APIModel):
    id: int
    occurred_at: datetime
    actor: str
    action: str
    entity_type: str | None
    entity_id: str | None
    details: dict[str, Any]
    request_id: str | None


class AuditPage(APIModel):
    items: list[AuditEventOut]
    total: int
    page: int
    page_size: int


class AlertDetail(APIModel):
    alert: AlertListItem
    assessment: Assessment
    notes: list[NoteOut]
    audit: list[AuditEventOut]
    allowed_transitions: list[AlertStatusT]
    allowed_actions: list[ReviewActionT]


class AlertUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    action: ReviewActionT | None = None
    status: AlertStatusT | None = None
    owner: OwnerT | None = None
    note: str | None = Field(default=None, max_length=2000)


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: str = Field(min_length=1, max_length=2000)


class WeeklyTrendPoint(APIModel):
    week_start: date
    delivered: int
    delayed: int
    delay_rate: float | None


class DashboardSummary(APIModel):
    as_of_date: date
    supplier_bands: BandCounts
    shipment_bands: BandCounts
    open_alerts: int
    open_alerts_by_action: dict[str, int]
    open_shipments: int
    high_exposure_share: float
    top_suppliers: list[SupplierListItem]
    recent_alerts: list[AlertListItem]
    weekly_trend: list[WeeklyTrendPoint]
    model: ModelSummary | None


class NetworkNode(APIModel):
    id: str
    label: str
    tier: int
    region: str | None
    band: BandT | None
    risk_index: float | None
    network_score: float | None
    is_synthetic: bool


class NetworkEdge(APIModel):
    source: str
    target: str
    relation_type: str
    weight: float


class NetworkGraph(APIModel):
    nodes: list[NetworkNode]
    edges: list[NetworkEdge]
    method: str
    decay: float


class SignalRefreshResult(APIModel):
    status: SignalStatus
    fetched: int
    upserted: int


class OutageToggle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool


class RowErrorOut(APIModel):
    row: int
    column: str
    value: str
    message: str


class ImportResult(APIModel):
    batch_id: str
    filename: str
    dry_run: bool
    status: Literal["completed", "rejected"]
    total_rows: int
    accepted_rows: int
    rejected_rows: int
    errors: list[RowErrorOut]
    errors_truncated: bool
    rescored: bool


class ResetResult(APIModel):
    as_of_date: str
    suppliers: int
    shipments: int
    observations: int
    events: int
    assessments: int
    alerts: int
    model_version: str
    duration_seconds: float


class ConfusionMatrix(APIModel):
    tn: int
    fp: int
    fn: int
    tp: int


class ModelMetrics(APIModel):
    role: Literal["baseline", "candidate", "champion"]
    pr_auc: float | None
    roc_auc: float | None
    brier: float
    precision: float
    recall: float
    f1: float
    accuracy: float
    threshold: float
    confusion_matrix: ConfusionMatrix
    val_pr_auc: float
    base_model: str | None = None


class CalibrationBin(APIModel):
    bin_low: float
    bin_high: float
    count: int
    mean_predicted: float | None
    observed_rate: float | None


class Calibration(APIModel):
    method: str
    before: list[CalibrationBin]
    after: list[CalibrationBin]


class ImportanceRow(APIModel):
    feature: str
    label: str
    importance: float
    std: float


class ForecastSummary(APIModel):
    method: str
    baseline: str
    target: str
    holdout_weeks: int
    suppliers_evaluated: int
    ses_mae: float | None
    naive_mae: float | None


class ReportSplit(SplitInfo):
    pass


class ModelReport(APIModel):
    """Evaluation report produced by training (TSD §10.4), read from the artifact file."""

    model_version: str
    generated_at: str
    seed: int
    data_label: str
    as_of_date: str
    target: str
    prediction_unit: str
    horizon: str
    base_rate_test: float
    split: ReportSplit
    features: list[str]
    champion: str
    threshold: float
    models: dict[str, ModelMetrics]
    calibration: Calibration
    global_importance: list[ImportanceRow]
    forecast: ForecastSummary
    limitations: list[str]
    dataset_sha256: str
    library_versions: dict[str, str]
