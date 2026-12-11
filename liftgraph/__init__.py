"""LiftGraph: an elevator-fleet diagnostic knowledge graph on Relate (embedded Cypher database)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_DIR = ROOT / "data" / "csv"
QUERY_DIR = ROOT / "graph" / "queries"
RULE_DIR = ROOT / "graph" / "rules"
DEFAULT_STORE = ROOT / "store" / "liftgraph.rl"
