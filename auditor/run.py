"""Step 1 CLI: target code -> CPG -> source-to-sink flows, printed per sink.

Usage:
  python -m auditor.run samples/vuln_app
  python -m auditor.run samples/vuln_app --skip-parse   # reuse out/cpg.bin
"""
import argparse
from pathlib import Path

from auditor.cpg import build_cpg, dedupe, extract_flows, load_flows

OUT = Path("out")

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("target", type=Path)
    ap.add_argument("--skip-parse", action="store_true")
    args = ap.parse_args()

    cpg_file = OUT / "cpg.bin" if args.skip_parse else build_cpg(args.target, OUT)
    flows = load_flows(extract_flows(cpg_file, OUT))
    grouped = dedupe(flows)

    print(f"\n[+] {len(flows)} paths, {len(grouped)} unique sinks\n")
    for key, paths in sorted(grouped.items()):
        shortest = min(paths, key=lambda f: len(f.steps))
        print(f"== SINK {key}  ({shortest.sink.method})  {shortest.sink.code}")
        for s in shortest.steps:
            print(f"     {s.line:>4}  {s.method:<16} {s.code}")
        print()

if __name__ == "__main__":
    main()
