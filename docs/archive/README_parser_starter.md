# IncidentIQ — Loghub 16-dataset parser audit starter

Copy the `backend/app/ingestion/parsers/all_loghub.py` and `scripts/validate_all_loghub.py` files into the corresponding paths in your project. Run from project root:

```bash
python -m scripts.validate_all_loghub
```

All 16 datasets are registered. **Patterns are preliminary and have not been validated against your local files**. Failed matches retain the full raw line in `ParseResult` (`parsed=False`). The audit compares available overlapping columns against each dataset's reference CSV and prints examples. Some source formats may require multiple patterns, special multiline handling, or XML/CSV parsing (especially Windows); update each parser using actual raw and reference files. Do not store records as confidently normalized until the audit passes. Existing validated BGL parser can remain authoritative.

Note: this is a first-pass format-audit module, not a production PostgreSQL ingestion implementation.
