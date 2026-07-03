# PlayerAuctions Automation Suite

A private Python automation suite designed to scrape competitor storefronts and bulk-publish Pokémon GO powerleveling offers on PlayerAuctions.

This suite consists of two core scripts: a Store Scraper (`pa_scraper.py`) to extract market data and a Bulk Publisher (`pa_publisher.py`) to asynchronously upload listings.

---

## Tool 1: The Store Scraper (`pa_scraper.py`)

A specialized web scraper that bypasses Cloudflare's bot protection to clone a target user's entire storefront.

### Core Functionality

* **Cloudflare Bypass:** Utilizes `curl_cffi` to spoof modern Chrome TLS fingerprints, allowing it to read server-side rendered (SSR) HTML without triggering Captchas.
* **Smart Parsing:** Uses `BeautifulSoup` to extract deeply nested titles, categories, and prices directly from the Document Object Model (DOM).
* **Auto-Pagination:** Automatically detects and navigates through all pages of a seller's store until the inventory is exhausted.
* **Category Normalization:** Automatically maps a competitor's category strings to the strict format required by the publisher script.
* **Seamless Export:** Completely overwrites and formats the local `offers.txt` file so it is immediately ready for the publisher script.

---

## Tool 2: The Bulk Publisher (`pa_publisher.py`)

An asynchronous uploader that reads `offers.txt` and pushes the listings directly to your PlayerAuctions store.

### Core Functionality

* **Asynchronous Execution:** Submits multiple requests efficiently using non-blocking I/O (`httpx` & `asyncio`).
* **Rich HTML Descriptions:** Automatically injects a highly formatted, CSS-styled HTML description template into every offer for a premium storefront appearance.
* **Rate-Limit Compliance:** Implements a strict 6-second delay between successful requests to prevent triggering the server's automated spam filters.
* **Strict Validation:** Pre-checks all offer prices (minimum $5.00) and category names before sending API requests to prevent malformed data from reaching the server.
* **Session Protection:** Automatically halts execution if the PlayerAuctions session cookie expires (401 Unauthorized) or if account-level macro rate limits are hit.

### Rate Limiting Insights

Through empirical testing, the PlayerAuctions endpoint enforces a fixed window rate limit threshold:

* **The Floor:** 1 request every 5 seconds.
* **Behavior:** Failed requests do not reset the server's internal cooldown timer. If a request is rejected with `Operated too frequent, please try again later`, the server measures the next window from the last successful request timestamp.
* **Production Delay:** Set to **6 seconds** to accommodate network jitter and ensure continuous operation.

---

## Configuration: The `offers.txt` File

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

### Example `offers.txt` Setup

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
3. The script will navigate the target store and generate a populated `offers.txt` file.

### Step 2: Publish Offers

1. Open your browser, log in to PlayerAuctions, and navigate to the Developer Tools (Network Tab).
2. Perform a quick action (such as clicking 'edit' on an existing offer) to generate a fresh network request.
3. Copy the entire raw `Cookie` string from the Request Headers.
4. Run the publisher script:
```bash
python pa_publisher.py

```


5. Paste the cookie string when prompted in the terminal.

**Note regarding session tokens:** Session cookies typically expire or rotate after 10 to 15 minutes. If you are processing large batches (100+ offers), the script will automatically pause and exit with a `401 Unauthorized` error when the session expires. You must acquire a fresh cookie from the browser network tab to resume the upload process.