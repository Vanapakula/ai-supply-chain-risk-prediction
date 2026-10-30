"""Enumerations and reference lists shared across the backend (TSD §4)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class TransportMode(StrEnum):
    SEA = "sea"
    AIR = "air"
    ROAD = "road"
    RAIL = "rail"


class ShipmentStatus(StrEnum):
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class EventType(StrEnum):
    WEATHER = "weather"
    PORT_CONGESTION = "port_congestion"
    LABOR_ACTION = "labor_action"
    GEOPOLITICAL = "geopolitical"
    INFRASTRUCTURE = "infrastructure"


class Band(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecommendedAction(StrEnum):
    MONITOR = "monitor"
    FLAG = "flag"
    ESCALATE = "escalate"
    MITIGATE = "mitigate"


class ReviewAction(StrEnum):
    FLAG = "flag"
    ESCALATE = "escalate"
    MITIGATE = "mitigate"


class AlertStatus(StrEnum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class EntityType(StrEnum):
    SUPPLIER = "supplier"
    SHIPMENT = "shipment"


class Criticality(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Source(StrEnum):
    SYNTHETIC_SEED = "synthetic_seed"
    FIXTURE = "fixture"
    CSV_IMPORT = "csv_import"
    LIVE_WEATHER = "live_weather"
    DATASET_PACK = "dataset_pack"


class RelationType(StrEnum):
    SUPPLIES_COMPONENT = "supplies_component"
    SUPPLIES_MATERIAL = "supplies_material"
    LOGISTICS_PARTNER = "logistics_partner"


class Persona(StrEnum):
    PLANNER = "planner"
    ANALYST = "analyst"
    RISK_MANAGER = "risk_manager"
    DEMO_ADMIN = "demo_admin"


VIEWER = "viewer"


@dataclass(frozen=True)
class Region:
    code: str
    name: str
    country: str
    lat: float
    lon: float


REGIONS: dict[str, Region] = {
    r.code: r
    for r in (
        Region("CN-E", "East China (Shanghai)", "China", 31.23, 121.47),
        Region("CN-S", "South China (Shenzhen)", "China", 22.54, 114.06),
        Region("VN-N", "Northern Vietnam (Hai Phong)", "Vietnam", 20.86, 106.68),
        Region("IN-W", "Western India (Mumbai)", "India", 19.08, 72.88),
        Region("DE-N", "Northern Germany (Hamburg)", "Germany", 53.55, 9.99),
        Region("MX-N", "Northern Mexico (Monterrey)", "Mexico", 25.69, -100.32),
        Region("US-W", "US West Coast (Los Angeles)", "United States", 34.05, -118.24),
        Region("US-G", "US Gulf Coast (Houston)", "United States", 29.76, -95.37),
    )
}

PRODUCT_CATEGORIES: tuple[str, ...] = (
    "electronic_components",
    "raw_materials",
    "packaging",
    "mechanical_parts",
    "chemicals",
    "temperature_controlled_materials",
)

CRITICALITY_ORDINAL: dict[str, int] = {"low": 0, "medium": 1, "high": 2}

OUR_COMPANY_ID = "OUR-CO"
OUR_COMPANY_LABEL = "Our Company (synthetic)"

DISCLAIMER = (
    "Synthetic demo data · Educational decision support · "
    "No autonomous actions — every response is decided by a person."
)

PERSONA_INFO: dict[str, dict[str, str]] = {
    Persona.PLANNER: {
        "label": "Priya — Procurement Planner",
        "description": "Reviews supplier risk; may flag, escalate, or record a mitigation plan.",
    },
    Persona.ANALYST: {
        "label": "Leo — Logistics Analyst",
        "description": "Reviews shipment risk; may flag or escalate; may import CSV data.",
    },
    Persona.RISK_MANAGER: {
        "label": "Morgan — Risk Manager",
        "description": "Owns escalations; may resolve escalated alerts and reopen closed ones.",
    },
    Persona.DEMO_ADMIN: {
        "label": "Dana — Demo Administrator",
        "description": (
            "Resets demo data, imports CSV, simulates external outages. Cannot review alerts."
        ),
    },
}
