# PlayerAuctions Automation Suite

Collect Pokémon GO boosting offers from PlayerAuctions storefronts and publish offers to your own store using a browser session cookie or the official Seller API.

## Project structure

```text
pa_scraper.py                   Scrapes a storefront into data/offers.csv
pa_cookie_publisher.py          Publishes with a browser session cookie
pa_api_publisher.py             Publishes with the official Seller API
common/pa_publisher.py          Shared credentials, CSV validation, and batch progress
.env.example                    Template for local publisher credentials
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

### Publish with a cookie

1. Sign in to PlayerAuctions. In your browser’s developer tools, open **Network**, open an existing offer for editing, and copy the full `Cookie` request header.
2. Run `python pa_cookie_publisher.py`.
3. Enter your username and paste the cookie when prompted. The publisher saves them in `.env`.

### Publish with the Seller API

1. Run `python pa_api_publisher.py`.
2. Enter your username, API key, and API secret if prompted. The publisher saves any missing values to `.env` and continues with the batch.

Get an approved seller API key and add your outgoing IP to its allowlist. [PlayerAuctions API key setup](https://support.playerauctions.com/hc/en-us/articles/58571689052697)

Each publisher resumes its own queue. An empty or missing queue starts a new batch from `data/offers.csv`.

For CSV rules, credentials, and interrupted-submission recovery, see [AGENTS.md](AGENTS.md).
