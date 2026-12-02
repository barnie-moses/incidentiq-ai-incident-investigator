# IncidentIQ — Loghub Dataset Acquisition and Processing

## Objective

IncidentIQ uses system logs to develop and evaluate an AI-assisted incident investigation workflow. This document records **where the initial data came from, how it is organized, what processing decisions were made, what has been tested, and what limitations remain**. It describes the initial Loghub sample collection and ingestion preparation, not a completed production ingestion or database deployment.

## Source and dataset acquisition

**Source:** [Loghub, maintained by logpai](https://github.com/logpai/loghub).

We obtained local copies of the **2,000-line sample log files** for the following 16 Loghub datasets:

| | | | |
|---|---|---|---|
| Android | Apache | BGL | Hadoop |
| HDFS | HealthApp | HPC | Linux |
| Mac | OpenSSH | OpenStack | Proxifier |
| Spark | Thunderbird | Windows | Zookeeper |

Each dataset is kept in its own directory, together with its Loghub structured reference CSV when available in the acquired sample set:

```text
data/
└── raw/
    └── loghub/
        ├── Android/
        │   ├── Android_2k.log
        │   └── Android_2k.log_structured.csv
        ├── Apache/
        │   ├── Apache_2k.log
        │   └── Apache_2k.log_structured.csv
        ├── .../
        └── Zookeeper/
            ├── Zookeeper_2k.log
            └── Zookeeper_2k.log_structured.csv
```

**Acquisition scope:** 16 datasets × 2,000 raw lines = **32,000 raw log lines**. These are the 2k samples, not the complete large-scale Loghub collections. The exact download command, source commit/revision, and retrieval date were not recorded in this document; do not treat this section as a reproducible, version-pinned download procedure. For a fully reproducible acquisition, record the upstream revision and file checksums alongside the download script.

The downloaded raw datasets are excluded from Git using `.gitignore`. This keeps the repository lightweight and avoids redistributing third-party data through the application's source repository. Anyone reproducing the work should obtain the datasets from Loghub and observe its license terms.

## Processing pipeline

```text
Loghub 2k raw log files
    ↓
Text line loading / iter_dataset()
    ↓
Dataset-specific regex matching / parse_line()
    ↓
ParseResult (parsed fields or raw-only fallback)
    ↓
normalize_log()
    ↓
LogEvent (shared IncidentIQ schema)
    ↓
Planned: persistent storage and incident investigation
```

**Relevant implementation files:**

- `backend/app/ingestion/parsers/all_loghub.py` — dataset registry, regular expressions, `ParseResult`, `parse_line()`, and `iter_dataset()`.
- `backend/app/ingestion/normalizer.py` — converts parser results to the shared `LogEvent` representation.
- `backend/app/schemas/log_event.py` — Pydantic model for normalized records.
- `scripts/validate_all_loghub.py` — compares parsed fields with available Loghub reference CSV columns.

To run the parser audit from the repository root, with the Python environment active:

```bash
python -m scripts.validate_all_loghub
```

## Important implementation decisions

### 1. Use a common schema without erasing dataset differences

The 16 datasets have different field names and timestamp conventions. IncidentIQ maps common information to `LogEvent` fields such as `message`, `component`, `node`, `level`, `pid`, `tid`, `timestamp`, and `original_timestamp`. Dataset identity and source location are retained using `dataset`, `source_file`, and `line_number`.

Fields that do not fit the common schema are retained in `extra_fields` rather than discarded. For example, dataset-specific identifiers and attributes can remain available for future investigation.

### 2. Preserve original evidence

Every normalized record keeps `raw_log`. This allows investigators to inspect the original text, compare normalized fields against their source, and revisit parsing decisions later. The raw text is not overwritten to force agreement with a reference CSV.

### 3. Do not drop unmatched records

A regex mismatch produces a `ParseResult` with `parsed=False`, empty extracted fields, and the original line intact. The normalizer then creates a `LogEvent` with `parse_status="raw_only"` and uses the original text as its message. This is preferable to silently losing potentially important incident evidence.

`parse_status="parsed"` means that the line matched a format pattern; **it does not guarantee that every extracted field is semantically correct**.

### 4. Keep parsing separate from normalization

`parse_line()` extracts fields according to each dataset's source format. `normalize_log()` maps those fields into the shared application model, converts supported numeric fields, and retains other extracted fields. Keeping these responsibilities separate makes it easier to improve a particular parser without redesigning the application schema.

### 5. Treat reference CSVs as validation aids, not the application schema

Loghub structured CSVs help check field extraction, but IncidentIQ is not required to reproduce every CSV field or whitespace choice exactly. Differences must be reviewed rather than automatically assumed to be harmless. A successful regex match and exact CSV agreement are two different measurements.

### 6. Avoid inventing timestamp information

Some logs lack a year or timezone. Their original time strings are preserved even when a reliable `datetime` cannot be created; for example, the tested Android record has `timestamp=null` and a populated `original_timestamp`. The current normalizer also makes a provisional UTC assumption for certain formats with a year or epoch timestamp. That assumption needs verification before relying on cross-system chronological analysis.

### 7. Keep this initial sample separate from future production data

The current data supports ingestion development and parser testing. It is not yet evidence of production reliability, incident-detection accuracy, or performance at the scale of the full Loghub collections.

## Validation results

### End-to-end normalization smoke tests

The first record from **all 16 datasets** successfully passed through `parse_line()` and `normalize_log()`. A subsequent test processed all 32,000 raw lines without raising a normalization exception:

| Measure | Result |
|---|---:|
| Datasets | 16 |
| Total raw log lines | 32,000 |
| Regex-matched lines | 31,981 |
| Unmatched, retained as raw-only | 19 |
| Regex match rate | 99.94% |
| Records processed by the normalization loop | 32,000 |

The **19 unmatched lines were from the Mac sample** in the earlier parser audit. They remain available as raw-only records. The test checked successful object creation and record counts; it was not a complete field-by-field accuracy test.

### Reference CSV audit

The earlier audit compared extracted overlapping fields against the provided structured CSVs. Exact matches varied by dataset:

| Dataset | Regex matched | Exact CSV rows / compared | Reported differing fields |
|---|---:|---:|---|
| Android | 2,000/2,000 | 1,974/2,000 | Content |
| Apache | 2,000/2,000 | 2,000/2,000 | None |
| BGL | 2,000/2,000 | 2,000/2,000 | None |
| Hadoop | 2,000/2,000 | 1,853/2,000 | Content |
| HDFS | 2,000/2,000 | 2,000/2,000 | None |
| HealthApp | 2,000/2,000 | 1,998/2,000 | Content |
| HPC | 2,000/2,000 | 2,000/2,000 | None |
| Linux | 2,000/2,000 | 920/2,000 | Content |
| Mac | 1,981/2,000 | 1,981/1,981 | None among matched rows |
| OpenSSH | 2,000/2,000 | 1,882/2,000 | Content |
| OpenStack | 2,000/2,000 | 2,000/2,000 | None |
| Proxifier | 2,000/2,000 | 1,969/2,000 | Content |
| Spark | 2,000/2,000 | 2,000/2,000 | None |
| Thunderbird | 2,000/2,000 | 1,997/2,000 | Content, Component |
| Windows | 2,000/2,000 | 2,000/2,000 | None |
| Zookeeper | 2,000/2,000 | 1,708/2,000 | Content |

These are **observed audit results**, not a claim that every source field is correctly parsed. In particular, the lower exact-agreement results for Linux and Zookeeper deserve further investigation. Some differences may reflect whitespace or field-boundary handling; the cause must be confirmed against actual raw lines before changing patterns.

## Known limitations and follow-up work

- Review the 19 unmatched Mac lines and decide whether additional patterns are needed.
- Inspect CSV disagreements, particularly `Content` extraction for Linux, Zookeeper, Hadoop, and OpenSSH.
- Verify timestamp formats and timezone assumptions for each dataset; handle missing years explicitly.
- Add automated tests for parsed and raw-only records, field types, and preservation of original evidence.
- Record upstream Loghub revision, download commands, checksums, and acquisition date for reproducibility.
- Connect normalized records to PostgreSQL and verify persistence separately; **database ingestion is not established by the parsing tests above**.

## Loghub license and attribution

**Original repository:** https://github.com/logpai/loghub

The datasets belong to their respective original providers and are distributed through the Loghub repository. The following license notice is reproduced from the Loghub license text supplied for this project. It must accompany any copies of the datasets:

> LICENSE OF LOGHUB
>
> The datasets are freely available for research or academic work, subject to
> the following condition: For any usage or distribution of the loghub datasets,
> please refer to the loghub repository URL (https://github.com/logpai/loghub)
> and cite the following loghub paper where applicable.
>
> Jieming Zhu, Shilin He, Pinjia He, Jinyang Liu, Michael R. Lyu. Loghub: A Large
> Collection of System Log Datasets for AI-driven Log Analytics. In ISSRE, 2023.
>
> The above license notice shall be included in all copies of the datasets.

**Important:** This README does not replace the requirement to include the above license notice when copying or distributing Loghub datasets. The permission described in the supplied notice is for research or academic work; other uses should be checked against the upstream repository and any applicable dataset-specific terms.

## References

Zhu, J., He, S., He, P., Liu, J., & Lyu, M. R. (2023). *Loghub: A large collection of system log datasets for AI-driven log analytics*. IEEE International Symposium on Software Reliability Engineering (ISSRE).

Jiang, Z., Liu, J., Huang, J., Li, Y., Huo, Y., Gu, J., Chen, Z., Zhu, J., & Lyu, M. R. (2024). *A large-scale evaluation for log parsing techniques: How far are we?* ACM SIGSOFT International Symposium on Software Testing and Analysis (ISSTA).

### BibTeX

```bibtex
@inproceedings{Loghub,
  author = {Jieming Zhu and Shilin He and Pinjia He and Jinyang Liu and Michael R. Lyu},
  title = {Loghub: {A} Large Collection of System Log Datasets for AI-driven Log Analytics},
  booktitle = {IEEE International Symposium on Software Reliability Engineering (ISSRE)},
  year = {2023}
}

@inproceedings{Loghub2,
  author = {Zhihan Jiang and Jinyang Liu and Junjie Huang and Yichen Li and Yintong Huo and Jiazhen Gu and Zhuangbin Chen and Jieming Zhu and Michael R. Lyu},
  title = {A Large-scale Evaluation for Log Parsing Techniques: How Far are We?},
  booktitle = {ACM SIGSOFT International Symposium on Software Testing and Analysis (ISSTA)},
  year = {2024}
}
```
