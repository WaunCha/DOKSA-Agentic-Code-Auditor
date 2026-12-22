"""Joern wrapper: build the code property graph and extract source-to-sink flows."""
import json
import shutil
import subprocess
from pathlib import Path

from auditor.models import Flow

ROOT = Path(__file__).resolve().parent.parent
FLOWS_SCRIPT = ROOT / "joern" / "flows.sc"

def _need(tool: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise SystemExit(f"[-] '{tool}' not found on PATH. Install Joern first (see README).")
    return path

def build_cpg(target: Path, out_dir: Path) -> Path:
    """Parse the target source code into a CPG file (cpg.bin)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cpg_file = out_dir / "cpg.bin"
    subprocess.run([_need("joern-parse"), str(target), "-o", str(cpg_file)], check=True)
    return cpg_file

def extract_flows(cpg_file: Path, out_dir: Path) -> Path:
    """Run the Joern script that writes all source-to-sink flows as JSON."""
    flows_file = out_dir / "flows.json"
    subprocess.run(
        [
            _need("joern"), "--script", str(FLOWS_SCRIPT),
            "--param", f"cpgFile={cpg_file.resolve()}",
            "--param", f"outFile={flows_file.resolve()}",
        ],
        check=True,
    )
    return flows_file

def load_flows(flows_file: Path) -> list[Flow]:
    return [Flow(**f) for f in json.loads(flows_file.read_text())]


def dedupe(flows: list[Flow]) -> dict[str, list[Flow]]:
    """Group paths by sink, since Joern often returns several paths to the same call."""
    grouped: dict[str, list[Flow]] = {}
    for f in flows:
        grouped.setdefault(f.key, []).append(f)
    return grouped

