"""Offline replay of archived judge cost lab, no API calls or invoice claims."""
import json
from collections import defaultdict
from pathlib import Path
from costlab.judge_replay import replay


def main():
    root = Path(__file__).resolve().parents[1] / 'runs'
    result = {}
    for variant, suffix in [('verdict_first',''),('reason_first','-reason_first')]:
        grouped = defaultdict(list)
        for line in (root / f'judge-cost-lab-2026-11-11{suffix}.jsonl').read_text().splitlines():
            row = json.loads(line)
            grouped[row['model']].append(row)
        result[variant] = {model:replay(rows) for model, rows in sorted(grouped.items())}
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
