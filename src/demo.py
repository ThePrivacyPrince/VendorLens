"""VendorLens end-to-end demo runner.

Loads a vendor profile from samples/, runs it through the
scoring pipeline, and produces a console report. Demonstrates
the V1 architecture even before intake scrapers are built.

Usage:
    python3 -m src.demo --vendor datadog

The 'intake' layer here loads from a JSON fixture rather than
scraping. Once Session 2 ships the real scraper, this same
orchestration runs against live trust center data.
"""
import argparse
import json
import time
from datetime import datetime
from pathlib import Path

from src.models.enums import (
    BusinessCriticality,
    DataClassification,
    DataResidency,
    SystemAccess,
)
from src.scoring.tier_assigner import (
    SecurityPosture,
    VendorContext,
    assess,
)


SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


def load_vendor_profile(vendor_slug: str) -> dict:
    """Load a vendor profile from the samples directory.
    
    In V1 production, this is replaced by the trust center
    scraper + compliance signals detector. The shape of the
    returned dict stays the same — that's the contract.
    """
    path = SAMPLES_DIR / f"{vendor_slug}_sample.json"
    if not path.exists():
        raise FileNotFoundError(
            f"No sample profile for {vendor_slug!r}. "
            f"Add {path} or use one of: "
            f"{[p.stem.replace('_sample', '') for p in SAMPLES_DIR.glob('*_sample.json')]}"
        )
    with open(path) as f:
        return json.load(f)


def build_context(profile: dict) -> VendorContext:
    """Convert a raw profile dict into a VendorContext for scoring."""
    return VendorContext(
        data_classification=DataClassification(profile["data_classification"]),
        system_access=SystemAccess(profile["system_access"]),
        user_population_affected=profile.get("user_population_affected", "many"),
        business_criticality=BusinessCriticality(profile["business_criticality"]),
        data_residency=DataResidency(profile["data_residency"]),
    )


def build_posture(profile: dict) -> SecurityPosture:
    """Convert a raw profile dict into a SecurityPosture for scoring."""
    signals = profile.get("compliance_signals", {})
    breaches = profile.get("breach_history", {})
    
    return SecurityPosture(
        soc2_type2=signals.get("soc2_type2", {}).get("present", False),
        soc2_current=signals.get("soc2_type2", {}).get("current", False),
        iso_27001=signals.get("iso_27001", {}).get("present", False),
        iso_current=signals.get("iso_27001", {}).get("current", False),
        hipaa=signals.get("hipaa", {}).get("present", False),
        pci_dss=signals.get("pci_dss", {}).get("present", False),
        has_trust_center=profile.get("trust_center_present", False),
        public_breaches=breaches.get("public_breaches", 0),
        breaches_were_scoped=breaches.get("scoped", True),
    )


def render_report(profile: dict, context: VendorContext, posture: SecurityPosture, result, elapsed_seconds: float) -> None:
    """Print a human-readable assessment report to stdout.
    
    Same content will be flowed into the PDF reporter in Session 7.
    """
    vendor = profile["vendor_name"]
    
    print()
    print("=" * 72)
    print(f"  VendorLens Assessment Report")
    print(f"  Vendor: {vendor}")
    print(f"  Generated: {datetime.utcnow().isoformat()}Z")
    print(f"  Duration: {elapsed_seconds:.2f}s")
    print("=" * 72)
    print()
    
    # Compliance signals section
    print("COMPLIANCE SIGNALS")
    print("-" * 72)
    signals = profile.get("compliance_signals", {})
    for framework, data in signals.items():
        if data.get("present"):
            currency = "CURRENT" if data.get("current") else "STALE"
            as_of = data.get("as_of", "unknown")
            print(f"  ✓ {framework.upper():<15} {currency:<10} as of {as_of}")
        else:
            print(f"  ✗ {framework.upper():<15} NOT DETECTED")
    print()
    
    # Logical access section
    print("LOGICAL ACCESS CONTROLS")
    print("-" * 72)
    la = profile.get("logical_access", {})
    for control, present in la.items():
        marker = "✓" if present else "✗"
        print(f"  {marker} {control.replace('_', ' ').upper()}")
    print()
    
    # Crypto posture section
    print("CRYPTOGRAPHIC POSTURE")
    print("-" * 72)
    crypto = profile.get("crypto_posture", {})
    for k, v in crypto.items():
        print(f"  • {k.replace('_', ' ').upper():<25} {v}")
    print()
    
    # Breach history section
    print("BREACH HISTORY")
    print("-" * 72)
    breaches = profile.get("breach_history", {})
    if breaches.get("public_breaches", 0) == 0:
        print("  No public breaches detected")
    else:
        print(f"  Public breaches: {breaches['public_breaches']}")
        print(f"  Most recent: {breaches.get('most_recent', 'unknown')}")
        print(f"  Scoped: {breaches.get('scoped', 'unknown')}")
        if breaches.get("notes"):
            print(f"  Notes: {breaches['notes']}")
    print()
    
    # Risk assessment section — the deterministic output
    print("MULTI-DIMENSIONAL RISK ASSESSMENT")
    print("-" * 72)
    print(f"  INHERENT RISK:   {result.inherent.value.upper()}")
    print(f"  RESIDUAL RISK:   {result.residual.value.upper()}")
    print()
    print("  Rationale:")
    for line in result.rationale:
        print(f"    • {line}")
    print()
    
    # Next steps (placeholder — Session 5+ will fill these with real AI synthesis)
    print("NEXT STEPS (AI SYNTHESIS LAYER — SESSIONS 5-6)")
    print("-" * 72)
    print("  Pending implementation:")
    print("    • Risk register generation with AI-synthesized risk descriptions")
    print("    • Outbound DDQ generation tailored to vendor category")
    print("    • Inbound DDQ auto-responder against policy library")
    print("    • Issue tracker entries for material findings")
    print()
    print(f"  Full PDF report will be generated to: reports/{profile['vendor_name'].lower()}_{datetime.utcnow().strftime('%Y-%m-%d')}.pdf")
    print()
    print("=" * 72)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a VendorLens demo assessment.")
    parser.add_argument(
        "--vendor",
        required=True,
        help="Vendor slug (e.g., 'datadog'). Looks up samples/<slug>_sample.json.",
    )
    args = parser.parse_args()
    
    start = time.time()
    
    print(f"\nAssessing {args.vendor}...")
    
    profile = load_vendor_profile(args.vendor)
    print(f"  ✓ Profile loaded from samples/")
    
    context = build_context(profile)
    print(f"  ✓ Vendor context constructed")
    
    posture = build_posture(profile)
    print(f"  ✓ Security posture extracted")
    
    result = assess(context, posture)
    print(f"  ✓ Multi-dimensional risk assessment complete")
    
    elapsed = time.time() - start
    
    render_report(profile, context, posture, result, elapsed)


if __name__ == "__main__":
    main()
