"""Replay the recorded archive only; no network or credentials needed."""
import json
from pathlib import Path
from costlab.ch01_evidence import audit_sessions
from costlab.invoice import summarise
from costlab.records import InvoiceLine


def main():
    root = Path(__file__).resolve().parents[1]
    rows = [json.loads(x) for x in (root/'runs/meter-2026-11-10.jsonl').read_text().splitlines()]
    result = audit_sessions(rows)
    fixture = json.loads((root/'fixtures/fieldstone_invoices.json').read_text())
    print('Evidence: replay of archived records, not a fresh API measurement or supplier invoice.')
    print('Fixture:', summarise(InvoiceLine(**r) for r in fixture['lines']))
    print(json.dumps(result, default=str, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
