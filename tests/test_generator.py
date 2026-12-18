"""Reproducibility: the same seed must produce the same data."""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_generator_is_deterministic():
    """Regenerate the dimensions and confirm the bytes are identical."""
    gen = ROOT / "data" / "generated"
    before = {f.name: _sha(f) for f in gen.glob("dim_*.csv")}
    assert before, "no dimension files to compare"
    subprocess.run([sys.executable, str(ROOT / "src/generator/generate.py")],
                   check=True, capture_output=True, cwd=ROOT)
    after = {f.name: _sha(f) for f in gen.glob("dim_*.csv")}
    assert before == after, "generator is not reproducible from the seed"


def test_config_scenarios_are_documented():
    sys.path.insert(0, str(ROOT / "src"))
    from generator import config as C
    required = {"mobile_checkout_completion", "desktop_checkout_completion",
                "low_conv_campaign_share", "cac_inflation_annual",
                "east_delay_from_month", "bulk_aov_multiplier", "festive_lift"}
    assert required.issubset(C.SCENARIO.keys())
    assert C.SCENARIO["mobile_checkout_completion"] < C.SCENARIO["desktop_checkout_completion"]
