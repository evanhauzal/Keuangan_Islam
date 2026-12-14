"""Reproduce live Jena evidence for disputed F01/F04/F05 without approving them."""
import json
from pathlib import Path

from audit.regression_probe_tahap3c import probe
from engine.warisan import calculate_inheritance
from tests.test_warisan import IntegrationLanjutan


if __name__ == '__main__':
    rows = [row for row in probe() if row['case'] in (1, 4, 5)]
    for row in rows:
        actual = calculate_inheritance(IntegrationLanjutan().case(row['case']), extended=True)
        row['final_status'] = actual['status']
        row['final_reason'] = actual.get('reasons', [])
        row['has_nominal'] = 'pembagian' in actual
    target = Path(__file__).resolve().parent.parent / 'hasil_uji' / 'audit' / 'TAHAP3D_F_CASES_LIVE.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print(target)
