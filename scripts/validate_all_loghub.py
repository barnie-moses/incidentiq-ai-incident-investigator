"""Audit all 16 formats against local Loghub 2k reference CSV files.

Run from project root: python -m scripts.validate_all_loghub
"""
import csv
from collections import Counter
from pathlib import Path

from backend.app.ingestion.parsers.all_loghub import DATASETS, iter_dataset

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data' / 'raw' / 'loghub'


def validate(dataset: str) -> dict:
    folder = DATA / dataset
    log = folder / f'{dataset}_2k.log'
    reference = folder / f'{dataset}_2k.log_structured.csv'
    if not log.exists():
        return {'dataset': dataset, 'status': 'missing log'}
    expected = {}
    if reference.exists():
        with reference.open(newline='', encoding='utf-8-sig') as f:
            for index, row in enumerate(csv.DictReader(f), 1):
                expected[int(row.get('LineId') or index)] = row
    total = matched = raw_only = correct = compared = 0
    mismatches = Counter()
    examples = []
    for record in iter_dataset(dataset, log):
        total += 1
        if not record.parsed:
            raw_only += 1
            if len(examples) < 3:
                examples.append(f'line {record.line_number}: no match: {record.raw_log[:120]}')
            continue
        matched += 1
        row = expected.get(record.line_number)
        if row is None:
            continue
        # Compare only common fields, not EventId/EventTemplate (a separate task).
        common = set(record.fields) & set(row)
        if not common:
            continue
        compared += 1
        wrong = [key for key in common if record.fields[key] != row[key]]
        if wrong:
            mismatches.update(wrong)
            if len(examples) < 3:
                examples.append(f'line {record.line_number}: mismatch {wrong}')
        else:
            correct += 1
    return {
        'dataset': dataset, 'status': 'audited', 'total': total,
        'format_matched': matched, 'raw_only': raw_only,
        'csv_compared': compared, 'csv_exact': correct,
        'mismatches': dict(mismatches), 'examples': examples,
        'reference_available': reference.exists(),
    }


def main():
    print('Dataset       Matched/Total  CSV exact/Compared  Notes')
    print('-' * 78)
    for dataset in DATASETS:
        r = validate(dataset)
        if r['status'] != 'audited':
            print(f'{dataset:13} {r["status"]}')
            continue
        print(f'{dataset:13} {r["format_matched"]:5}/{r["total"]:<5}  '
              f'{r["csv_exact"]:5}/{r["csv_compared"]:<5}  '
              f'{"no reference CSV" if not r["reference_available"] else r["mismatches"]}')
        for example in r['examples']:
            print('   ', example)
    print('\nImportant: matches are not proof of correctness; inspect mismatches and refine patterns.')


if __name__ == '__main__':
    main()
