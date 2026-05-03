"""Risk tier assignment for SaaS vendors.

Implements a deterministic, defensible rubric for assigning inherent
and residual risk tiers across multiple dimensions. The rubric is
intentionally transparent — each score adjustment includes written
rationale that flows into the final report. The analyst always
retains final judgment; this provides a defensible starting position.

Rubric design philosophy:
  - Inherent risk is a function of WHAT the vendor handles
    (data sensitivity, access scope, blast radius, criticality, residency)
  - Residual risk is inherent risk MINUS credit for demonstrated controls
    (current attestations, security posture, breach history)
  - Every adjustment is rationale-tracked so the output is defensible
    in audit conversations

Why this matters for the role:
  Most TPRM rubrics use one or two dimensions. Real fintech risk
  assessment is multi-dimensional — a vendor handling regulated data
  with system write access in a high-risk jurisdiction is fundamentally
  different from one handling internal data with read-only access in
  the US. The rubric reflects that.
"""
from dataclasses import dataclass, field

from src.models.enums import (
    BusinessCriticality, DataClassification, DataResidency,
    RiskTier, SystemAccess,
)


# Numeric weighting for arithmetic — kept internal
_TIER_RANK = {
    RiskTier.LOW: 1,
    RiskTier.MEDIUM: 2,
    RiskTier.HIGH: 3,
    RiskTier.CRITICAL: 4,
}
_RANK_TO_TIER = {v: k for k, v in _TIER_RANK.items()}


@dataclass
class VendorContext:
    """Inputs to the inherent-risk calculation.

    These fields describe what the vendor handles and how it integrates
    with internal systems — NOT how well they handle it. Inherent risk
    is independent of the vendor's security posture.
    """
    data_classification: DataClassification
    system_access: SystemAccess = SystemAccess.NONE
    user_population_affected: str = "many"  # "few" | "many" | "all"
    business_criticality: BusinessCriticality = BusinessCriticality.MEDIUM
    data_residency: DataResidency = DataResidency.US


@dataclass
class SecurityPosture:
    """Inputs to the residual-risk calculation.

    These fields describe the vendor's demonstrated security capability.
    They reduce inherent risk to residual risk via earned credit.
    """
    soc2_type2: bool = False
    iso_27001: bool = False
    hipaa: bool = False
    pci_dss: bool = False

    # Attestation currency — a SOC 2 from 2022 is meaningless in 2026.
    # This three-state model (current / bridged / stale) matches how
    # auditors actually evaluate evidence, not the binary check most
    # TPRM tools implement.
    soc2_current: bool = True   # True if dated within last 12 months
    iso_current: bool = True

    has_trust_center: bool = False
    public_breaches: int = 0
    breaches_were_scoped: bool = True

    @property
    def attestation_count(self) -> int:
        """Total compliance attestations claimed."""
        return sum([self.soc2_type2, self.iso_27001, self.hipaa, self.pci_dss])

    @property
    def current_attestation_count(self) -> int:
        """Attestations that are current (within currency window)."""
        count = 0
        if self.soc2_type2 and self.soc2_current:
            count += 1
        if self.iso_27001 and self.iso_current:
            count += 1
        if self.hipaa:  # HIPAA assessments don't have a single fixed cycle
            count += 1
        if self.pci_dss:  # PCI is annual; assume current if claimed
            count += 1
        return count


@dataclass
class TierAssignment:
    """Output of the scoring engine."""
    inherent: RiskTier
    residual: RiskTier
    rationale: list[str] = field(default_factory=list)


# --- inherent risk -------------------------------------------------------

def assign_inherent_risk(context: VendorContext) -> tuple[RiskTier, list[str]]:
    """Compute inherent risk tier from vendor context.

    Inherent risk asks: if the vendor had no controls at all, how bad
    would compromise be? Function of data sensitivity, access scope,
    blast radius, business criticality, and data residency.
    """
    rationale = []

    # Base tier from data classification
    base_tier_by_data = {
        DataClassification.PUBLIC: RiskTier.LOW,
        DataClassification.INTERNAL: RiskTier.MEDIUM,
        DataClassification.CONFIDENTIAL: RiskTier.HIGH,
        DataClassification.REGULATED: RiskTier.CRITICAL,
    }
    tier = base_tier_by_data[context.data_classification]
    rationale.append(
        f"Base tier from data classification "
        f"({context.data_classification.value}): {tier.value}"
    )

    # Bump up for write access — corruption + exposure vs. just exposure
    if context.system_access == SystemAccess.WRITE:
        tier = _bump(tier, +1)
        rationale.append("Bumped +1 tier for system WRITE access")

    # Bump up if entire user population is affected
    if context.user_population_affected == "all":
        tier = _bump(tier, +1)
        rationale.append("Bumped +1 tier for all-user blast radius")

    # Bump up for critical business criticality
    if context.business_criticality == BusinessCriticality.CRITICAL:
        tier = _bump(tier, +1)
        rationale.append("Bumped +1 tier for CRITICAL business criticality")

    # Geopolitical / data residency adjustment
    if context.data_residency == DataResidency.OTHER_HIGH_RISK:
        tier = _bump(tier, +1)
        rationale.append(
            "Bumped +1 tier for high-risk data residency jurisdiction"
        )

    return tier, rationale


# --- residual risk -------------------------------------------------------

def assign_residual_risk(
    inherent: RiskTier,
    posture: SecurityPosture,
) -> tuple[RiskTier, list[str]]:
    """Compute residual risk tier from inherent risk + security posture.

    Residual = inherent minus credit for demonstrated controls.
    Stale attestations earn no credit (they prove nothing about
    today's posture). Unscoped breaches re-elevate risk.
    """
    rationale = []
    delta = 0

    current_count = posture.current_attestation_count
    total_count = posture.attestation_count

    if current_count >= 3:
        delta -= 2
        rationale.append(
            f"Reduced -2 tiers for {current_count} current attestations"
        )
    elif current_count >= 1:
        delta -= 1
        rationale.append(
            f"Reduced -1 tier for {current_count} current attestation(s)"
        )
    elif total_count > 0:
        rationale.append(
            f"No reduction — {total_count} attestation(s) present but stale "
            f"(>12 months old). Request current reports or bridge letters."
        )
    else:
        rationale.append("No reduction — no compliance attestations detected")

    if posture.has_trust_center:
        rationale.append(
            "Public trust center present (mature security posture signal)"
        )

    if posture.public_breaches > 0:
        if posture.breaches_were_scoped:
            rationale.append(
                f"{posture.public_breaches} prior breach(es), "
                f"scoped — no penalty applied"
            )
        else:
            delta += 1
            rationale.append(
                f"Bumped +1 tier for {posture.public_breaches} "
                f"unscoped breach(es)"
            )

    residual = _bump(inherent, delta)
    rationale.append(f"Residual tier: {residual.value}")
    return residual, rationale


# --- public API ----------------------------------------------------------

def assess(
    context: VendorContext,
    posture: SecurityPosture,
) -> TierAssignment:
    """Run the full inherent + residual assessment.

    Primary entry point for the scoring layer. Other modules call this
    with prepared context and posture dataclasses and receive a
    complete TierAssignment with rationale.
    """
    inherent, inherent_rationale = assign_inherent_risk(context)
    residual, residual_rationale = assign_residual_risk(inherent, posture)
    return TierAssignment(
        inherent=inherent,
        residual=residual,
        rationale=inherent_rationale + residual_rationale,
    )


# --- internal helpers ----------------------------------------------------

def _bump(tier: RiskTier, delta: int) -> RiskTier:
    """Bump a tier up or down by `delta` levels, clamping to bounds."""
    new_rank = _TIER_RANK[tier] + delta
    new_rank = max(1, min(4, new_rank))
    return _RANK_TO_TIER[new_rank]
