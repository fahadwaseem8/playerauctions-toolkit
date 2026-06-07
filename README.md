# PlayerAuctions Bulk Offers Script

A private, asynchronous Python script to bulk-create and manage Pokémon GO powerleveling offers on PlayerAuctions using `httpx` and `asyncio`.

## Core Functionality

* **Asynchronous Execution:** Submits multiple requests efficiently using non-blocking I/O.
* **Persistent Logging:** Automatically appends execution details, request metrics, and API responses to `offers.log` alongside standard terminal output.
* **Rate-Limit Compliance:** Implements a strict 6-second delay between successful requests to prevent triggering the server's spam filter.
* **Strict Validation:** Pre-checks all offer prices and category names before sending API requests to prevent malformed data from reaching the server.
* **Session Protection:** Automatically halts execution if the PlayerAuctions session cookie expires (401 Unauthorized) or if account-level macro rate limits are hit.

---

## Rate Limiting Insights

Through empirical testing on 2026-06-06, the PlayerAuctions endpoint enforces a fixed window rate limit threshold:

* **The Floor:** 1 request every 5 seconds.
* **Behavior:** Failed requests (due to rate limits) do *not* reset the server's internal cooldown timer. If a request is rejected with `Operated too frequent, please try again later`, the server measures the next window from the last *successful* request timestamp.
* **Production Delay:** Set to **6 seconds** to accommodate network jitter and minor server response fluctuations.

---

## 🛠 Configuration: The `offers.txt` File

The script relies on a local `offers.txt` file to generate the listings. Every single offer must be placed on its own line using a strict, pipe-separated (`|`) format.

### Line Format

**`Title string (can contain pipes) | Price | Category`**

* **Title:** The name of your service. You *can* use pipes `|` inside the title for styling (e.g., `Fast | Safe`). The script safely reads from right to left to find the price and category.
* **Price:** **MUST BE $5.00 OR HIGHER.** PlayerAuctions enforces a hard $5 minimum. Decimals are fully supported (e.g., `14.99`). Do not include the `$` symbol.
* **Category:** Must exactly match one of the predefined categories listed below.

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

## Requirements and Environment

### Prerequisites

* Python 3.8 or higher
* Valid authentication cookies from an active PlayerAuctions session.

### Dependencies

Install the required HTTP client library:

```bash
pip install httpx

```

---

## 🚀 Running the Script

1. Open your browser, log in to PlayerAuctions, and open the Developer Tools (Network Tab).
2. Perform a quick action (like clicking edit on an offer) to generate a fresh network request.
3. Copy the entire raw `Cookie` string from the Request Headers.
4. Run the script in your terminal:
```bash
python main.py

```


5. Paste the cookie string when prompted by the terminal (or hardcode it into the `COOKIE` variable in `main.py`).

**Note:** Session cookies typically expire or rotate after 10–15 minutes. If running massive batches (100+ offers), the script will automatically pause and exit with a `401 Unauthorized` error when the session dies. You will need to grab a fresh cookie from the browser to resume.
