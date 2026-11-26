# PlayerAuctions Automation Suite

Two Python scripts for collecting Pokémon GO powerleveling offers from PlayerAuctions storefronts and publishing offers to your own store.

## Project structure

```text
pa_scraper.py                   Scrapes a storefront into data/offers.csv
pa_cookie_publisher.py          Publishes offers and tracks batch progress
data/offers.example.csv         Sample input for a manually prepared batch
assets/offers.description.html  Listing description template
runtime/                       Local logs, publisher settings, and batch state
```

## Setup

Use Python 3.8 or later and run these commands in PowerShell from the project root.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS and Linux, activate the environment with `source venv/bin/activate`.

## Run

### Prepare offers

```bash
python pa_scraper.py
```

Enter the target seller’s username to generate `data/offers.csv`. For a manually prepared batch, copy `data/offers.example.csv` to `data/offers.csv` and edit the rows.

### Publish offers

1. Sign in to PlayerAuctions. In your browser’s developer tools, open **Network**, open an existing offer for editing, and copy the full `Cookie` request header.
2. Run `python pa_cookie_publisher.py`.
3. Enter your username and paste the cookie when prompted.

The publisher resumes a queue that contains offers. An empty or missing queue starts a new batch from `data/offers.csv`.

For CSV rules, session behavior, and interrupted-submission recovery, see [AGENTS.md](AGENTS.md).
