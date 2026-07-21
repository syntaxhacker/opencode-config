#!/usr/bin/env python3
"""Combine multiple JSON element arrays into a single .excalidraw file.

Usage:
    python3 combine.py sec1.json sec2.json sec3.json -o output.excalidraw
    python3 combine.py ~/diagram-sec*.json -o ~/diagram.excalidraw

Each input file must be a JSON array of Excalidraw elements.
The combiner merges them, validates IDs, and wraps in the excalidraw envelope.
"""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Combine Excalidraw section files")
    parser.add_argument("inputs", nargs="+", type=Path, help="JSON files containing element arrays")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output .excalidraw file")
    args = parser.parse_args()

    all_elements = []
    seen_ids = set()

    for path in sorted(args.inputs):
        if not path.exists():
            print(f"WARNING: {path} not found, skipping", file=sys.stderr)
            continue

        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            print(f"ERROR: Invalid JSON in {path}: {e}", file=sys.stderr)
            sys.exit(1)

        if isinstance(data, dict) and "elements" in data:
            elements = data["elements"]
        elif isinstance(data, list):
            elements = data
        else:
            print(f"ERROR: {path} must be a JSON array or {{elements: [...]}}", file=sys.stderr)
            sys.exit(1)

        for el in elements:
            eid = el.get("id", "")
            if eid in seen_ids:
                print(f"WARNING: Duplicate ID '{eid}' in {path}, skipping element", file=sys.stderr)
                continue
            seen_ids.add(eid)
            all_elements.append(el)

    # Validate boundElements references
    dangling = 0
    for el in all_elements:
        for binding in (el.get("boundElements") or []):
            if binding["id"] not in seen_ids:
                print(f"WARNING: {el['id']} binds to missing element '{binding['id']}'", file=sys.stderr)
                dangling += 1
        cid = el.get("containerId")
        if cid and cid not in seen_ids:
            print(f"WARNING: {el['id']} has missing containerId '{cid}'", file=sys.stderr)
            dangling += 1

    diagram = {
        "type": "excalidraw",
        "version": 2,
        "source": "https://excalidraw.com",
        "elements": all_elements,
        "appState": {
            "viewBackgroundColor": "#ffffff",
            "gridSize": 20
        },
        "files": {}
    }

    args.output.write_text(json.dumps(diagram, indent=2))
    print(f"Combined {len(all_elements)} elements from {len(args.inputs)} files → {args.output}")
    if dangling:
        print(f"  ({dangling} dangling references)", file=sys.stderr)


if __name__ == "__main__":
    main()
