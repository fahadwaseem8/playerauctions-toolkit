# PlayerAuctions Automation Suite

A private Python automation suite designed to scrape competitor storefronts and bulk-publish Pokémon GO powerleveling offers on PlayerAuctions.

This suite currently has two scripts: a Store Scraper (`pa_scraper.py`) to extract market data and a cookie-based Bulk Publisher (`pa_cookie_publisher.py`) to upload listings. A separate `pa_api_publisher.py` is planned for later.

The scripts stay in the project root. The offer input and example are in `data/`, the description template is in `assets/`, and local logs, credentials, and resume state are in the Git-ignored `runtime/` folder. The cookie publisher resumes from `runtime/cookie/offers_remaining.txt` when that file exists; otherwise it starts from `data/offers.txt`. An empty remaining-offers file means the batch is complete; delete it to start a new batch.

---

## Tool 1: The Store Scraper (`pa_scraper.py`)

A specialized web scraper that bypasses Cloudflare's bot protection to clone a target user's entire storefront.

### Core Functionality

* **Cloudflare Bypass:** Utilizes `curl_cffi` to spoof modern Chrome TLS fingerprints, allowing it to read server-side rendered (SSR) HTML without triggering Captchas.
* **Smart Parsing:** Uses `BeautifulSoup` to extract deeply nested titles, categories, and prices directly from the Document Object Model (DOM).
* **Auto-Pagination:** Automatically detects and navigates through all pages of a seller's store until the inventory is exhausted.
* **Category Normalization:** Automatically maps a competitor's category strings to the strict format required by the publisher script.
* **Seamless Export:** Completely overwrites and formats `data/offers.txt` so it is immediately ready for the publisher script.

---

## Tool 2: The Cookie Publisher (`pa_cookie_publisher.py`)

An asynchronous uploader that reads `data/offers.txt` and pushes the listings directly to your PlayerAuctions store.

### Core Functionality

* **Asynchronous Execution:** Submits multiple requests efficiently using non-blocking I/O (`httpx` & `asyncio`).
* **Rich HTML Descriptions:** Automatically injects a highly formatted, CSS-styled HTML description template into every offer for a premium storefront appearance.
* **Rate-Limit Compliance:** Implements a strict 5-second delay between successful requests to prevent triggering the server's automated spam filters.
* **Strict Validation:** Pre-checks all offer prices (minimum $5.00) and category names before sending API requests to prevent malformed data from reaching the server.
* **Session Management & Protection:** Features an automatic token refresh system. If the session expires (401 Unauthorized), the script attempts to refresh the cookie in the background and seamlessly continues. If the refresh fails or account-level macro rate limits are hit, execution safely halts.
* **Interrupted submissions:** Each offer POST has a 60-second total deadline. If the connection fails, times out, or is interrupted before the result is known, the script leaves `runtime/cookie/pending_submission.txt` and stops. Before restarting, check whether that offer appears in your PlayerAuctions account. If it does and the matching line remains in `runtime/cookie/offers_remaining.txt`, remove one matching line. Then delete `pending_submission.txt` and rerun.

### Rate Limiting Insights

Through empirical testing, the PlayerAuctions endpoint enforces a fixed window rate limit threshold:

* **The Floor:** 1 request every 5 seconds.
* **Behavior:** Failed requests do not reset the server's internal cooldown timer. If a request is rejected with `Operated too frequent, please try again later`, the server measures the next window from the last successful request timestamp.
* **Production Delay:** Set to **5 seconds** to accommodate network jitter and ensure continuous operation.

---

## Configuration: The `runtime/cookie/config.json` File

The cookie publisher uses `runtime/cookie/config.json` to store your PlayerAuctions `username` and `cookie` locally.
* **Auto-Saving:** You don't need to manually create this file. On your first run, the script will prompt you for your credentials in the terminal and automatically generate or update it.
* **Auto-Updating:** When the script successfully refreshes an expired session token, it immediately saves the new cookie string to this file.
* **Auto-Clearing:** If a token refresh fails and the session is truly dead, the script automatically clears the expired cookie from the file, ensuring it will smoothly prompt you for a fresh one on your next run.
* **Ignored in Git:** The `.gitignore` ignores `runtime/`, keeping your session tokens, resume state, and logs out of version control.

---

## Configuration: The `data/offers.txt` File

While the scraper generates this file automatically, you can also create or edit it manually. Every single offer must be placed on its own line using a strict, pipe-separated (`|`) format.

### Line Format

**`Title string (can contain pipes) | Price | Category`**

* **Title:** The name of your service. You may use pipes `|` inside the title for styling. The script reads from right to left to isolate the price and category.
* **Price:** **MUST BE $5.00 OR HIGHER.** PlayerAuctions enforces a strict $5 minimum. Decimals are fully supported (e.g., `14.99`). Do not include the `$` symbol.
* **Category:** Must exactly match one of the predefined categories.

### Available Categories

You must type these exactly as written (case-sensitive) at the end of your line:

* `Levelling`
* `Powerleveling`
* `Pokemon Catching`
* `Item Farming`
* `Pokecoin Farming`
* `Pokemon Trading`
* `Shundo Farming`
* `Stardust Farming`
* `Custom Offer`

### Example `data/offers.txt` Setup

```text
10 Million XP Grind | 6,500 Catches | 2-4x Random Shinies | 12 | Levelling
Basic Community Day Farming | 1 Hour Playtime | Candies + Shinies | 5.50 | Powerleveling
Pilot Platinum Medal Completion | 10,000,000 Trade Distance KM | Fast Delivery | 14.99 | Pokemon Trading

```

---

## Requirements and Setup

### Prerequisites

* Python 3.8 or higher.
* A valid authentication cookie from an active PlayerAuctions session (required for the publisher script).

### Setup & Dependencies

1. **Create and Activate Virtual Environment (Recommended):**
   ```powershell
   # Create the virtual environment
   python -m venv venv

   # Activate the virtual environment (Windows)
   venv\Scripts\activate
   ```
   *(For macOS/Linux, use `source venv/bin/activate`)*

   > [!TIP]
   > **PowerShell Execution Policy Error:** If you get a `SecurityError` indicating that script execution is disabled on your system, run the following command to temporarily permit script execution for your current shell session, then try activating again:
   > ```powershell
   > Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
   > ```

2. **Install Required Libraries:**
   ```bash
   pip install -r requirements.txt
   ```

---

## Execution Workflow

### Step 1: Scrape a Competitor (Optional)

If you wish to clone a store's layout and pricing to use as a baseline:

1. Run the scraper in your terminal:
```bash
python pa_scraper.py

```


2. Enter the target username (e.g., `gamingtrade`) when prompted.
3. The script will navigate the target store and generate a populated `data/offers.txt` file.

### Step 2: Publish Offers

1. Open your browser, log in to PlayerAuctions, and navigate to the Developer Tools (Network Tab).
2. Perform a quick action (such as clicking 'edit' on an existing offer) to generate a fresh network request.
3. Copy the entire raw `Cookie` string from the Request Headers.
4. Run the publisher script:
```bash
python pa_cookie_publisher.py

```


5. Paste the cookie string when prompted in the terminal.

**Note regarding session tokens:** Session cookies typically expire or rotate after 10 to 15 minutes. The script now handles this for you using an automated token refresh mechanism! If the session expires while processing large batches, the script automatically attempts to fetch a fresh cookie via the PlayerAuctions API, saves it to `runtime/cookie/config.json`, and seamlessly resumes the upload process. If the refresh completely fails (e.g., if the refresh token itself is dead), it will wipe the expired cookie from the config and safely halt, prompting you to grab a fresh cookie from your browser on the next run.
