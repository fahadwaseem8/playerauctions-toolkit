# Project reference

Use [README.md](README.md) for setup and run commands.

<!-- postman-cli:installation:start -->
Postman CLI is installed on this device, and can be used for API Engineering work.
<!-- postman-cli:installation:end -->

## Scripts and runtime files

- `pa_scraper.py` fetches server-rendered storefront pages with `curl_cffi` using Chrome impersonation. It parses offer titles, prices, and categories with BeautifulSoup, follows pages until no offers remain, and stops when it detects a Cloudflare challenge. It normalizes category names to the publisher’s accepted values and overwrites `data/offers.csv` when it finds offers. It removes commas from scraped titles and strips dollar signs and thousands separators from prices. Logs go to `runtime/scraper.log`.
- `pa_cookie_publisher.py` uses the browser session cookie and logs to `runtime/cookie/publisher.log`.
- `pa_api_publisher.py` uses the official Seller API and logs to `runtime/api/publisher.log`.
- Both publishers use `common/pa_publisher.py` to validate CSV rows, track batch progress, and load `assets/offers.description.html`. They submit offers sequentially with `httpx` and `asyncio`.
- The scripts resolve local input, `.env`, and runtime paths from the project root or from the executable’s folder. The PyInstaller workflow bundles the description template with each publisher.

## Offer CSV

Use `title,price,category` as the header and one offer per row. See [data/offers.example.csv](data/offers.example.csv).

- Use standard ASCII characters in titles. You can use pipes for styling. Omit commas to keep titles unquoted. Spell out `+` or use `&`.
- Enter prices of at least `5.00`. Decimals are supported. Omit the dollar sign and thousands separators.
- Enter one of these case-sensitive categories.

| Category | Category |
| --- | --- |
| `Levelling` | `Pokemon Trading` |
| `Powerleveling` | `Shundo Farming` |
| `Pokemon Catching` | `Stardust Farming` |
| `Item Farming` | `Custom Offer` |
| `Pokecoin Farming` | |

```csv
title,price,category
10 Million XP Grind | 6500 Catches | 2-4x Random Shinies,12.00,Levelling
Basic Community Day Farming | 1 Hour Playtime | Candies & Shinies,5.50,Powerleveling
Pilot Platinum Medal Completion | 10000000 Trade Distance KM | Fast Delivery,14.99,Pokemon Trading
```

## Queue and recovery

- A fresh batch shuffles the source offers and saves the order to `offers_remaining.csv` in `runtime/cookie/` or `runtime/api/`. The publisher removes one matching row after each confirmed success. Definitively rejected rows stay queued. A queue with no offer rows starts a new batch on the next run. Running both publishers against the same input starts two independent batches.
- On startup, existing text queues and pending submissions are migrated to CSV with their rows in the same order. The publisher can also convert the old text input if `data/offers.csv` is missing.
- Each offer POST has a 60-second deadline. If the request times out, the connection fails, or the script is interrupted before it can confirm the outcome, the publisher leaves `pending_submission.csv` in its runtime folder and blocks the next run.
- Before restarting, check the pending offer in your PlayerAuctions account. If it was created and the corresponding row remains in `offers_remaining.csv`, remove one matching row and keep the header. Delete `pending_submission.csv` after resolving the outcome, then rerun the publisher.

## Credentials and sessions

- `.env` holds the shared `PA_USERNAME`, the cookie publisher’s `PA_COOKIE`, and the Seller API’s `PA_API_KEY` and `PA_API_SECRET`. `.env`, `runtime/`, and `data/offers.csv` are Git-ignored. `.env.example` contains placeholders.
- Each publisher prompts for its missing `.env` values and saves the entries before continuing. Cookie and API credentials use hidden input. The cookie publisher also saves refreshed cookies to `.env`.
- Session cookies have typically expired or rotated after 10 to 15 minutes. On HTTP 401, the cookie publisher attempts a refresh, saves the refreshed cookie, and retries the offer once. If authentication cannot be restored, it clears `PA_COOKIE` and stops. The next run prompts for a fresh cookie.

## Seller API

- The API key needs approval for seller offer management and an allowlisted outgoing IP. [API key setup](https://support.playerauctions.com/hc/en-us/articles/58571689052697)
- The API publisher checks account prevalidation, the Pokémon GO game entry, and the queued boosting category IDs before creating offers. The current three-column CSV supports categories without a subcategory. The Seller API requires titles of 8 to 150 characters, and publishing sends acceptance of the Secure Seller Delivery Agreement. [Boosting offer flow](https://support.playerauctions.com/hc/en-us/articles/59528735920281) · [Create Boosting Offer](https://support.playerauctions.com/hc/en-us/articles/58910046914457)
- Requests use `X-PA-API-KEY`, a Unix timestamp in seconds in `X-PA-TIMESTAMP`, and a hex HMAC-SHA256 signature in `X-PA-SIGN`. The signed bytes are the API key, timestamp, and exact request body concatenated in that order. GET requests sign an empty body. [PlayerAuctions API documentation](https://support.playerauctions.com/hc/en-us/articles/58370185051929-PlayerAuctions-API-Documentation)
- The API publisher stops on a rejected create request and resumes from the same queue on the next run. A timeout, network failure, or server error during creation keeps the pending row for reconciliation.

## Rate limits

- Both publishers wait five seconds between queued offers and stop on throttling. The Seller API documents hourly creation quotas of 200 for seller levels 0–3 and 400 for levels 4–5, with one creation per product type every five seconds. [PlayerAuctions API documentation](https://support.playerauctions.com/hc/en-us/articles/58370185051929-PlayerAuctions-API-Documentation)
- Previous cookie-publisher testing observed one accepted request per five seconds. A rejection with `Operated too frequent, please try again later` did not reset that interval.

## PowerShell setup troubleshooting

If PowerShell blocks virtual-environment activation with a `SecurityError`, set the execution policy for the current PowerShell process and retry activation.

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```
