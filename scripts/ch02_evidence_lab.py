"""Chapter 2: offline historical evidence replay and synthetic OCR decision."""
from pathlib import Path
from decimal import Decimal as D
import json
from costlab.ch02_evidence import (reasoning_replay, xai_replay, tool_count_replay,
                                   billed_output_replay, ocr_expected_cost)

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1] / 'runs'
    result = dict(mode='offline archived usage replay; recorded grader flags, no fresh API or invoice',
                  reasoning=reasoning_replay(root), xai=xai_replay(root),
                  tool_counts=tool_count_replay(root), billed_output=billed_output_replay(root),
                  synthetic_ocr=dict(vision=str(ocr_expected_cost(D('0.003196'),D('0.02'),D('2'))),
                                     ocr=str(ocr_expected_cost(D('0.00385'),D('0.01'),D('2')))))
    print(json.dumps(result, indent=2))
