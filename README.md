# PlayerAuctions Bulk Offers Script

A private, asynchronous Python script to bulk-create and manage Pokémon GO powerleveling offers on PlayerAuctions using `httpx` and `asyncio`.

## Core Functionality
* **Asynchronous Execution:** Submits multiple requests efficiently using non-blocking I/O.
* **Persistent Logging:** Automatically appends execution details, request metrics, and API responses to `offers.log` alongside standard terminal output.
* **Rate-Limit Compliance:** Implements a strict 6-second delay between successful requests to prevent triggering the server's spam filter.

## Rate Limiting Insights
Through empirical testing on 2026-06-06, the PlayerAuctions endpoint enforces a fixed window rate limit threshold:
* **The Floor:** 1 request every 5 seconds.
* **Behavior:** Failed requests (due to rate limits) do *not* reset the server's internal cooldown timer. If a request is rejected with `Operated too frequent, please try again later`, the server measures the next window from the last *successful* request timestamp.
* **Production Delay:** Set to **6 seconds** to accommodate network jitter and minor server response fluctuations.

## Requirements and Environment

### Prerequisites
* Python 3.8 or higher
* Valid authentication cookies from an active PlayerAuctions session.

### Dependencies
Install the required HTTP client library:
```bash
pip install httpx