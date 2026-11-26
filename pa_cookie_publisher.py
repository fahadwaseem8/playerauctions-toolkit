import asyncio
import atexit
import logging
import re
import sys

import httpx

from common.pa_publisher import (
    ENV_FILE,
    GAME_ID,
    OFFER_DURATION_DAYS,
    REQUEST_DEADLINE_SECONDS,
    ROOT_DIR,
    TOTAL_UNIT,
    AmbiguousSubmissionError,
    OfferBatch,
    SubmissionHalt,
    load_credentials,
    load_description,
    save_env,
    setup_logging,
)


COOKIE_RUNTIME_DIR = ROOT_DIR / "runtime" / "cookie"
BATCH = OfferBatch(COOKIE_RUNTIME_DIR)
TEMP_FILE = BATCH.queue_file
ENDPOINT = "https://offer-api.playerauctions.com/api/offers/powerleveling"


async def refresh_token(client: httpx.AsyncClient, headers: dict) -> bool:
    """Attempt to refresh the authentication tokens."""
    refresh_url = "https://account-api.playerauctions.com/api/SignIn/RefreshToken"
    refresh_headers = headers.copy()
    refresh_headers["Host"] = "account-api.playerauctions.com"
    refresh_headers["Origin"] = "https://www.playerauctions.com"

    try:
        logging.info("Attempting to refresh session token...")
        response = await asyncio.wait_for(
            client.post(refresh_url, headers=refresh_headers),
            timeout=REQUEST_DEADLINE_SECONDS,
        )
        response.raise_for_status()
        resp_data = response.json()

        if resp_data.get("isSuccess") and "data" in resp_data:
            new_access = resp_data["data"].get("accessToken")
            new_refresh = resp_data["data"].get("refreshToken")

            if new_access and new_refresh:
                # Update headers in place
                cookie_str = headers.get("Cookie", "")

                # Replace tokens in cookie string
                cookie_str = re.sub(r"(Production_access_token=)[^;]*", rf"\g<1>{new_access}", cookie_str)
                cookie_str = re.sub(r"(Production_refresh_token=)[^;]*", rf"\g<1>{new_refresh}", cookie_str)

                headers["Cookie"] = cookie_str

                save_env(ENV_FILE, PA_COOKIE=cookie_str)

                logging.info("Session token successfully refreshed and saved to .env.")
                return True
            else:
                logging.error("Refresh API succeeded but tokens were missing from response.")
        else:
            logging.error("The token refresh request was rejected.")

    except Exception as e:
        logging.error(f"Failed to refresh token: {type(e).__name__} - {str(e)}")

    return False

async def post_offer(client: httpx.AsyncClient, headers: dict, payload: dict, retry_on_401: bool = True) -> bool:
    """Posts a single offer. Returns True on success (accepted by server), False otherwise."""
    title_short = payload["title"][:15]
    try:
        response = await asyncio.wait_for(
            client.post(ENDPOINT, headers=headers, json=payload),
            timeout=REQUEST_DEADLINE_SECONDS,
        )
        response.raise_for_status()

        resp_data = response.json()

        # --- AUTO-HALT LOGIC FOR PA RATE LIMITS ---
        if resp_data.get("message") == "Request too many times.":
            logging.error("CRITICAL: Macro Rate Limit (Hourly/Daily) reached!")
            logging.error(f"Remaining offers are saved in '{TEMP_FILE}'. Re-run the script after an hour to resume.")
            logging.error("The server is blocking further actions. Aborting script to protect account.")
            raise SubmissionHalt()

        if resp_data.get("isSuccess"):
            logging.info(f"Success: {title_short}... | Offer ID: {resp_data.get('data', {}).get('offerId')} | Price: ${payload['price']:.2f}")
            return True
        else:
            logging.warning(f"Rejected: {title_short}... | Message: {resp_data.get('message')}")
            return False

    except httpx.HTTPStatusError as e:
        # --- 401 AUTO-HALT FOR EXPIRED SESSIONS ---
        if e.response.status_code == 401:
            if retry_on_401:
                logging.warning(f"401 Unauthorized for '{title_short}...'. Attempting to refresh token...")
                if await refresh_token(client, headers):
                    # Retry the offer once
                    return await post_offer(client, headers, payload, retry_on_401=False)

            logging.error(f"CRITICAL: 401 Unauthorized on '{title_short}...'.")
            logging.error("Your API session cookie has expired and could not be refreshed.")
            logging.error(f"Remaining offers are saved in '{TEMP_FILE}'. Grab a fresh cookie and re-run the script to resume.")
            try:
                save_env(ENV_FILE, PA_COOKIE="")
                logging.info(f"Cleared the expired cookie from '{ENV_FILE}'.")
            except OSError as exc:
                logging.error(f"Could not clear the expired cookie from '{ENV_FILE}': {exc}")
            raise SubmissionHalt()

        if e.response.status_code >= 500:
            raise AmbiguousSubmissionError(
                f"Server returned HTTP {e.response.status_code} for '{title_short}...'."
            ) from e
        if e.response.status_code == 429:
            logging.error(f"Rate limited for '{title_short}...'. Remaining offers are saved in '{TEMP_FILE}'.")
            raise SubmissionHalt() from e
        logging.error(f"HTTP Error for '{title_short}...': {e.response.status_code} - {e.response.text}")
    except asyncio.TimeoutError as e:
        raise AmbiguousSubmissionError(
            f"No complete response within {REQUEST_DEADLINE_SECONDS} seconds for '{title_short}...'."
        ) from e
    except httpx.RequestError as e:
        raise AmbiguousSubmissionError(
            f"Network error ({type(e).__name__}) for '{title_short}...'."
        ) from e
    except Exception as e:
        if isinstance(e, (AmbiguousSubmissionError, SubmissionHalt)):
            raise
        raise AmbiguousSubmissionError(
            f"Could not confirm the response for '{title_short}...': {type(e).__name__}."
        ) from e
    return False


def cookie_headers(live_cookie):
    return {
        "Host": "offer-api.playerauctions.com",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.6",
        "Content-Type": "application/json",
        "Origin": "https://member.playerauctions.com",
        "Sec-GPC": "1",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
        "Sec-Ch-Ua": '"Brave";v="149", "Chromium";v="149", "Not)A;Brand";v="24"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Cookie": live_cookie
    }


async def main():
    print("--- PlayerAuctions Cookie Publisher ---")

    try:
        offers = BATCH.load()
        if not offers:
            return 0

        credentials = load_credentials(
            ENV_FILE,
            ("PA_USERNAME", "PlayerAuctions username", False),
            ("PA_COOKIE", "complete session cookie", True),
        )
        description = load_description(credentials["PA_USERNAME"])
        headers = cookie_headers(credentials["PA_COOKIE"])
        async with httpx.AsyncClient(timeout=30.0) as client:
            async def submit(offer):
                payload = {
                    "offerId": None,
                    "gameId": GAME_ID,
                    "title": offer.title,
                    "offerDesc": description,
                    "offerDuration": OFFER_DURATION_DAYS,
                    "agreeCheck": True,
                    "price": offer.price,
                    "totalUnit": TOTAL_UNIT,
                    "parentItemId": offer.category_id,
                    "itemId": "",
                    "actionType": "",
                }
                return await post_offer(client, headers, payload)

            await BATCH.publish(offers, submit)
    except SubmissionHalt:
        return 1
    except AmbiguousSubmissionError as exc:
        logging.error(f"{exc} Check '{BATCH.pending_file}' before restarting.")
        return 1
    except (OSError, ValueError) as exc:
        logging.error(str(exc))
        return 1
    return 0


def _pause_on_exit():
    input("\nPress Enter to exit...")


if __name__ == "__main__":
    setup_logging(COOKIE_RUNTIME_DIR)
    if sys.stdin.isatty():
        atexit.register(_pause_on_exit)
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        logging.error(f"Interrupted. If '{BATCH.pending_file}' exists, check whether that offer was created before restarting.")
        sys.exit(130)
