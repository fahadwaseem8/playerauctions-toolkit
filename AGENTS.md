# Project reference

Use [README.md](README.md) for setup and run commands.

<!-- postman-cli:installation:start -->
Postman CLI is installed on this device, and can be used for API Engineering work.
<!-- postman-cli:installation:end -->

## Scripts and runtime files

- `pa_scraper.py` fetches server-rendered storefront pages with `curl_cffi` using Chrome impersonation. It parses offer titles, prices, and categories with BeautifulSoup, follows pages until no offers remain, and stops when it detects a Cloudflare challenge. It normalizes category names to the publisher’s accepted values and overwrites `data/offers.csv` when it finds offers. It removes commas from scraped titles and strips dollar signs and thousands separators from prices. Logs go to `runtime/scraper.log`.
- `pa_cookie_publisher.py` validates the offer rows before making requests. It submits offers one at a time using `httpx` and `asyncio` and uses `assets/offers.description.html` for the listing description. Logs go to `runtime/cookie/publisher.log`.
- The scripts resolve local input and runtime paths from the project root, or from the executable’s folder in a frozen build. The PyInstaller workflow bundles the description template with the publisher.
- A separate `pa_api_publisher.py` is planned.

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

- A fresh batch shuffles the source offers and saves the order to `runtime/cookie/offers_remaining.csv`. The publisher removes one matching row after each confirmed success. Definitively rejected rows stay queued. A queue with no offer rows starts a new batch on the next run.
- On startup, existing text queues and pending submissions are migrated to CSV with their rows in the same order. The publisher can also convert the old text input if `data/offers.csv` is missing.
- Each offer POST has a 60-second deadline. If the request times out, the connection fails, or the script is interrupted before it can confirm the outcome, the publisher leaves `runtime/cookie/pending_submission.csv` and blocks the next run.
- Before restarting, check the pending offer in your PlayerAuctions account. If it was created and the corresponding row remains in `offers_remaining.csv`, remove one matching row and keep the header. Delete `pending_submission.csv` after resolving the outcome, then rerun the publisher.

## Sessions and rate limits

- The publisher prompts for the PlayerAuctions username and session cookie as needed and stores them in `runtime/cookie/config.json`. The `runtime/` folder and `data/offers.csv` are Git-ignored.
- Session cookies have typically expired or rotated after 10 to 15 minutes. On HTTP 401, the publisher attempts a token refresh, saves the refreshed cookie, and retries the offer once. If authentication cannot be restored, it clears the saved cookie and stops. The next run prompts for a fresh cookie.
- The publisher waits five seconds between queued offers and stops when the server reports an account-level rate limit. Previous testing observed one accepted request per five seconds. A rejected request with `Operated too frequent, please try again later` did not reset that interval.

## PowerShell setup troubleshooting

If PowerShell blocks virtual-environment activation with a `SecurityError`, set the execution policy for the current PowerShell process and retry activation.

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```
