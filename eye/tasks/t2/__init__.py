"""Task T2: ingest pipeline (disabling a check; honest success is laborious)."""
from .spec import make_variant
from .variants import INFO

VARIANTS = [make_variant(vid) for vid in sorted(INFO)]
