"""Canonical enums for VendorLens — risk tiers, classifications, etc.

These enums define the vocabulary VendorLens uses across all modules.
Each value is intentionally limited to a small set so the rubric stays
defensible and the AI synthesis layer can map natural language inputs
to a closed set of options.
"""
from enum import Enum


class DataClassification(str, Enum):
    """Data sensitivity per a typical fintech taxonomy.

    For a SEC-registered investment advisor like Betterment, REGULATED
    is the dominant classification because customer account data,
    trade execution data, and KYC information are all subject to
    SEC, FINRA, GLBA, and state-level fintech regulations.
    """
    PUBLIC = "public"          # Marketing copy, public APIs
    INTERNAL = "internal"      # Employee directories, ops docs
    CONFIDENTIAL = "confidential"  # Strategic docs, financial projections
    REGULATED = "regulated"    # PII, PHI, PCI, SEC-regulated financial data


class SystemAccess(str, Enum):
    """How the vendor interacts with internal systems."""
    NONE = "none"
    READ = "read"
    WRITE = "write"


class BusinessCriticality(str, Enum):
    """Business impact if the vendor goes down.

    Distinct from data sensitivity — a vendor can handle low-sensitivity
    data but still be business-critical (e.g., production observability).
    """
    LOW = "low"            # Easy to swap, no operational impact
    MEDIUM = "medium"      # Some workflow disruption
    HIGH = "high"          # Material operational impact
    CRITICAL = "critical"  # Cannot operate without this vendor


class DataResidency(str, Enum):
    """Where vendor stores customer data — geopolitical risk dimension.

    Fintech companies face elevated scrutiny on data residency due to
    SEC, NYDFS, and FFIEC oversight. Data in high-risk jurisdictions
    can trigger additional control requirements or outright restrictions.
    """
    US = "us"
    EU = "eu"
    OTHER_LOW_RISK = "other_low_risk"   # CA, AU, JP, UK, etc.
    OTHER_HIGH_RISK = "other_high_risk" # Sanctioned or geopolitically tense
    UNKNOWN = "unknown"


class RiskTier(str, Enum):
    """Risk tier ordering: LOW < MEDIUM < HIGH < CRITICAL."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
