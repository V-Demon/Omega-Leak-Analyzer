# Ω Omega Leak Analyzer v3.0

> **Signal-based authenticity analysis for credential leak files**  
> Discriminate real breaches from synthetic/fake datasets using 15+ independent statistical signals.

---

## Overview

**Omega Leak Analyzer** is a forensic analysis tool for credential dump files (combo lists, database leaks). It evaluates the **authenticity** of a leak by running a battery of statistical tests and behavioral heuristics on the data — helping researchers and security analysts determine whether a file represents a genuine breach or a fabricated / padded dataset.

The tool produces:
- A **global authenticity score** (0–100) with a confidence-weighted verdict
- A **detailed interactive HTML report** with embedded charts
- An optional **JSON export** of all computed metrics

> ⚠️ **Disclaimer:** This tool is intended exclusively for legitimate security research, threat intelligence, and defensive purposes. Analyzing leaked credentials must comply with applicable laws. The author assumes no liability for misuse.

---

## Features

- **15 independent statistical signals**, each contributing a weighted sub-score:

| # | Signal | What it measures |
|---|--------|-----------------|
| 01 | Top-passwords | % of passwords matching known weak/common passwords |
| 02 | Email domains | Distribution realism of email providers |
| 03 | Usernames | Human-like vs algorithmically generated username patterns |
| 04 | Duplicates | Email/password duplicate rate |
| 05 | Hash mix | Ratio of known vs unknown hash formats |
| 06 | Password entropy | Average entropy (bits) across the dataset |
| 07 | Zipf fit | Password frequency follows Zipf's law (natural language) |
| 08 | Network graph | Tripartite graph analysis (email ↔ username ↔ password) |
| 09 | Temporal patterns | Seasonality / year patterns in passwords |
| 10 | Benford's law | First-digit distribution of numeric tokens |
| 11 | Canary tokens | Detection of test/honeypot entries |
| 12 | Cultural patterns | Multi-language cultural password fingerprinting (FR/EN/DE/RU/ES) |
| 13 | TLD validity | Proportion of invalid or implausible email TLDs |
| 14 | Sequentiality | Detection of sequential or incremental password patterns |
| 15 | Length distribution | Password length distribution profile |

- **Hash detection & rainbow table lookup**: MD5, SHA-1, SHA-256, SHA-512, bcrypt, md5crypt, sha256crypt, sha512crypt, Argon2, PBKDF2, scrypt
- **Statistical hypothesis tests**: Kolmogorov-Smirnov, Chi², Anderson-Darling, Benford
- **Bayesian calibration** of the final score
- **Auto-detection** of file delimiter (CSV, TSV, TXT, pipe-separated…)
- **Interactive HTML report** with matplotlib charts embedded as base64
- **JSON export** for pipeline integration

---

## Requirements

- Python **3.8+**
- `matplotlib` *(optional but recommended for chart generation)*

Install dependencies:

```bash
pip install matplotlib
```

No other third-party packages are required — the tool uses only the Python standard library otherwise.

---

## Installation

```bash
git clone https://github.com/your-username/omega-leak-analyzer.git
cd omega-leak-analyzer
pip install matplotlib        # optional
```

---

## Usage

```bash
python omega_leak_analyzer.py <file> [options]
```

### Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `filepath` | *(required)* | Path to the leak file (CSV / TSV / TXT) |
| `--delimiter CHAR` | auto | Field delimiter character |
| `--username-col N` | `0` | Column index for usernames |
| `--email-col N` | `1` | Column index for emails |
| `--password-col N` | `2` | Column index for passwords / hashes |
| `--report FILE` | `leak_report.html` | Output HTML report path |
| `--json FILE` | *(none)* | Export results to JSON |
| `--sample N` | *(all)* | Analyze only the first N lines |
| `--verbose` | off | Enable verbose output |
| `--no-charts` | off | Disable matplotlib chart generation |

### Examples

```bash
# Basic analysis
python omega_leak_analyzer.py leak.txt

# Large file — sample 100k rows, verbose mode
python omega_leak_analyzer.py bigdump.txt --sample 100000 --verbose

# Custom column order + JSON export
python omega_leak_analyzer.py leak.csv --email-col 0 --username-col 1 --password-col 2 --json results.json

# Full output
python omega_leak_analyzer.py combo.txt --json results.json --report report.html
```

---

## Output

### Terminal report

A summary table is printed to stdout immediately after analysis:

```
================================================================================
         OMEGA LEAK AUTHENTICITY ANALYZER v3.0 -- Rapport
================================================================================
  Score global  : 74/100
  Verdict       : PROBABLY REAL  (HIGH confidence)
  Lignes totales    : 1,000,000
  Entrees valides   : 987,432
  ...
  SIGNAUX:
  [01] Top-passwords   :   62.5/100  (18.3% crackes)
  [02] Email domains   :   80.0/100  (91.2% communs)
  ...
================================================================================
```

### HTML report

A self-contained `leak_report.html` file is generated, featuring:
- A color-coded verdict banner (FAKE → PROBABLY FAKE → UNCERTAIN → PROBABLY REAL → REAL)
- Per-signal score gauges
- Charts: hash type distribution, top email domains, password length distribution, entropy histogram
- Alert list for anomalous signals
- Sample of cracked hashes

### JSON export

When `--json` is specified, all computed metrics are exported as a structured JSON object, suitable for integration into automated pipelines or dashboards.

---

## Score & Verdict interpretation

| Score | Verdict |
|-------|---------|
| 0–20 | 🔴 **FAKE** — Highly likely synthetic or fabricated |
| 20–40 | 🟠 **PROBABLY FAKE** — Strong algorithmic patterns detected |
| 40–60 | 🟡 **UNCERTAIN** — Mixed or inconclusive signals |
| 60–80 | 🟢 **PROBABLY REAL** — Consistent with genuine breach behavior |
| 80–100 | ✅ **REAL** — High confidence authentic breach |

The confidence level (LOW / MEDIUM / HIGH) reflects the agreement across independent signals.

---

## Supported file formats

The tool expects a delimited text file where each row contains at minimum a **username**, an **email address**, and a **password or hash**. Column order is configurable. Supported delimiters are auto-detected: `,` `;` `\t` `:` `|`.

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

Areas of interest:
- Additional hash format support (NTLM, LM, MySQL, Drupal…)
- Extended rainbow tables
- Additional cultural password corpora
- CLI progress bar for large files
- JSONL / streaming mode for very large datasets
