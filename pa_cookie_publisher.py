import asyncio
import csv
# pyrefly: ignore [missing-import]
import httpx
import logging
import random
import sys
import os
import atexit
import re
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", ROOT_DIR))
DATA_DIR = ROOT_DIR / "data"
COOKIE_RUNTIME_DIR = ROOT_DIR / "runtime" / "cookie"
CONFIG_FILE = COOKIE_RUNTIME_DIR / "config.json"
DESCRIPTION_FILE = RESOURCE_DIR / "assets" / "offers.description.html"
COOKIE_RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

def _pause_on_exit():
    input("\nPress Enter to exit...")
atexit.register(_pause_on_exit)

def save_config(username=None, cookie=None):
    """Updates the config file with the provided username or cookie."""
    config_file = CONFIG_FILE
    data = {"username": "", "cookie": ""}
    if os.path.exists(config_file):
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data.update(json.load(f))
        except Exception:
            pass # ignore parse errors, we will overwrite it
            
    if username is not None:
        data["username"] = username
    if cookie is not None:
        data["cookie"] = cookie
        
    try:
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        logging.error(f"Failed to save config: {e}")

# --- LOGGING CONFIGURATION ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(COOKIE_RUNTIME_DIR / "publisher.log", encoding="utf-8"), 
        logging.StreamHandler()             
    ]
)

# --- SCRIPT CONFIGURATION ---
ENDPOINT = "https://offer-api.playerauctions.com/api/offers/powerleveling"
# You can hardcode your username/cookie here, or leave them blank to be prompted in the terminal
USERNAME = ""
COOKIE = "" 
FILE_NAME = DATA_DIR / "offers.csv"
TEMP_FILE = COOKIE_RUNTIME_DIR / "offers_remaining.csv"
PENDING_FILE = COOKIE_RUNTIME_DIR / "pending_submission.csv"
OFFER_COLUMNS = ("title", "price", "category")
REQUEST_DEADLINE_SECONDS = 60
# Number of units to list for each offer (e.g. 100 means 100 units per offer slot)
TOTAL_UNIT = 100

# Reference IDs for different service categories
CATEGORY_IDS = {
    "Custom Offer": 3295,
    "Levelling": 523,
    "Pokemon Catching": 4615,
    "Item Farming": 4066,
    "Pokecoin Farming": 4068,
    "Pokemon Trading": 4069,
    "Shundo Farming": 5683,
    "Stardust Farming": 4067,
    "Powerleveling": 4615
}

try:
    with open(DESCRIPTION_FILE, "r", encoding="utf-8") as f:
        SIMPLE_DESC = f.read()
except FileNotFoundError:
    logging.error(f"CRITICAL ERROR: '{DESCRIPTION_FILE}' not found. Please create it and restart.")
    sys.exit(1)

def read_offer_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        try:
            header = next((row for row in reader if row), None)
            if header is None:
                return
            if tuple(header) != OFFER_COLUMNS:
                raise ValueError(f"'{path}' must start with the CSV header {','.join(OFFER_COLUMNS)}.")
            for row in reader:
                if not row:
                    continue
                if len(row) != len(OFFER_COLUMNS):
                    raise ValueError(f"'{path}' on line {reader.line_num}: expected title, price, and category.")
                yield reader.line_num, tuple(row)
        except csv.Error as exc:
            raise ValueError(f"'{path}' on line {reader.line_num}: {exc}") from exc


def write_offer_rows(path, rows):
    temporary_file = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=path.parent,
        prefix=f"{path.stem}.", suffix=".tmp", delete=False,
    )
    temporary_path = Path(temporary_file.name)
    try:
        with temporary_file:
            writer = csv.writer(temporary_file)
            writer.writerow(OFFER_COLUMNS)
            writer.writerows(rows)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def parse_offer_row(row, line_number, source_file):
    """Validate a CSV row and convert it to a publishable offer."""
    title, price_str, category_str = (field.strip() for field in row)
    location = f"'{source_file}' on line {line_number}"

    if not title.isascii():
        raise ValueError(f"{location}: Title contains non-ASCII characters: '{title}'. Use standard keyboard characters.")
    if "+" in title:
        raise ValueError(f"{location}: Title contains '+': '{title}'. Use 'Plus', '&', or 'and'.")

    try:
        price = round(float(price_str), 2)
    except ValueError as exc:
        raise ValueError(f"{location}: '{price_str}' is not a valid price.") from exc
    if price < 5.00:
        raise ValueError(f"{location}: Price is ${price:.2f}. PlayerAuctions requires a minimum of $5.00.")

    if category_str not in CATEGORY_IDS:
        raise ValueError(f"{location}: Unknown category '{category_str}'. Valid categories: {', '.join(CATEGORY_IDS)}.")

    return {
        "offerId": None,
        "gameId": 7464,
        "title": title,
        "offerDesc": SIMPLE_DESC,
        "offerDuration": 30,
        "agreeCheck": True,
        "price": price,
        "totalUnit": TOTAL_UNIT,
        "parentItemId": CATEGORY_IDS[category_str],
        "itemId": "",
        "actionType": "",
        "_source_row": row,
    }


def read_legacy_offer_rows(path):
    with path.open(encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, 1):
            if not line.strip():
                continue
            row = tuple(field.strip() for field in line.rsplit("|", 2))
            if len(row) != 3:
                raise ValueError(f"'{path}' on line {line_number}: expected title, price, and category separated by '|'.")
            yield line_number, row


def migrate_legacy_state(csv_path):
    legacy_path = csv_path.with_suffix(".txt")
    if not legacy_path.exists():
        return

    rows = [row for _, row in read_legacy_offer_rows(legacy_path)]
    if csv_path.exists():
        if [row for _, row in read_offer_rows(csv_path)] != rows:
            raise ValueError(f"'{csv_path}' and '{legacy_path}' contain different rows. Reconcile both files before continuing.")
    else:
        write_offer_rows(csv_path, rows)
    legacy_path.unlink()
    logging.info(f"Migrated '{legacy_path}' to '{csv_path}'.")


def load_offers():
    if TEMP_FILE.exists():
        offers = [parse_offer_row(row, line_number, TEMP_FILE) for line_number, row in read_offer_rows(TEMP_FILE)]
        if offers:
            logging.info(f"Resuming with {len(offers)} remaining offers from '{TEMP_FILE}'.")
            return offers, TEMP_FILE

    legacy_path = FILE_NAME.with_suffix(".txt")
    if not FILE_NAME.exists() and legacy_path.exists():
        offers = [parse_offer_row(row, line_number, legacy_path) for line_number, row in read_legacy_offer_rows(legacy_path)]
        write_offer_rows(FILE_NAME, (offer["_source_row"] for offer in offers))
        logging.info(f"Converted '{legacy_path}' to '{FILE_NAME}'.")
    else:
        offers = [parse_offer_row(row, line_number, FILE_NAME) for line_number, row in read_offer_rows(FILE_NAME)]

    random.shuffle(offers)
    write_offer_rows(TEMP_FILE, (offer["_source_row"] for offer in offers))
    logging.info(f"Saved {len(offers)} offers from '{FILE_NAME}' in randomized order to '{TEMP_FILE}'.")
    return offers, FILE_NAME


def remove_from_temp_file(source_row):
    """Remove the first matching CSV row after a successful upload."""
    try:
        remaining = [row for _, row in read_offer_rows(TEMP_FILE)]
        if source_row not in remaining:
            logging.warning(f"Could not find the offer row in '{TEMP_FILE}'.")
            return False
        remaining.remove(source_row)
        write_offer_rows(TEMP_FILE, remaining)
        if not remaining:
            logging.info(f"All offers uploaded. The queue at '{TEMP_FILE}' is empty.")
        return True
    except (OSError, ValueError) as exc:
        logging.error(f"Failed to update '{TEMP_FILE}': {exc}")
        return False


class AmbiguousSubmissionError(Exception):
    """The request may have reached the server, but its result is unknown."""


class SubmissionHalt(Exception):
    """A definitive response requires stopping the batch."""


def mark_pending(source_row):
    write_offer_rows(PENDING_FILE, [source_row])


def clear_pending():
    PENDING_FILE.unlink(missing_ok=True)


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
                
                # Save the new cookie string to config
                save_config(cookie=cookie_str)
                
                logging.info("Session token successfully refreshed and saved to config.")
                return True
            else:
                logging.error("Refresh API succeeded but tokens were missing from response.")
        else:
            logging.error(f"Refresh API failed. Response: {resp_data}")
            
    except Exception as e:
        logging.error(f"Failed to refresh token: {type(e).__name__} - {str(e)}")
        
    return False

async def post_offer(client: httpx.AsyncClient, headers: dict, offer: dict, retry_on_401: bool = True) -> bool:
    """Posts a single offer. Returns True on success (accepted by server), False otherwise."""
    title_short = offer.get('title')[:15]
    # Strip internal tracking field before sending to the API
    payload = {k: v for k, v in offer.items() if k != "_source_row"}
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
            logging.info(f"Success: {title_short}... | Offer ID: {resp_data.get('data', {}).get('offerId')} | Price: ${offer.get('price'):.2f}")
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
                    return await post_offer(client, headers, offer, retry_on_401=False)
                    
            logging.error(f"CRITICAL: 401 Unauthorized on '{title_short}...'.")
            logging.error("Your API session cookie has expired and could not be refreshed.")
            logging.error(f"Raw API response: {e.response.text}")
            logging.error(f"Remaining offers are saved in '{TEMP_FILE}'. Grab a fresh cookie and re-run the script to resume.")
            save_config(cookie="")
            logging.info(f"Cleared the expired cookie from {CONFIG_FILE}.")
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

async def main():
    print("--- PlayerAuctions Bulk Offers Production Script ---")

    try:
        migrate_legacy_state(PENDING_FILE)
        migrate_legacy_state(TEMP_FILE)
        if PENDING_FILE.exists():
            logging.error(f"An earlier submission has an unknown outcome. See '{PENDING_FILE}'.")
            logging.error(f"Check your PlayerAuctions offers. If it was created and its row is still in '{TEMP_FILE}', remove one matching row. Then delete '{PENDING_FILE}' and rerun.")
            sys.exit(1)

        offers, source_file = load_offers()
    except (OSError, ValueError) as exc:
        logging.error(f"Could not load offer files: {exc}")
        sys.exit(1)

    if not offers:
        logging.info(f"No offers found in '{source_file}'.")
        return

    pa_username = USERNAME.strip()
    live_cookie = COOKIE.strip()
    
    config_file = CONFIG_FILE
    if not os.path.exists(config_file):
        save_config()
        logging.info(f"Created default '{config_file}'.")
        
    if os.path.exists(config_file):
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                config_data = json.load(f)
                if not pa_username:
                    pa_username = config_data.get("username", "").strip()
                if not live_cookie:
                    live_cookie = config_data.get("cookie", "").strip()
        except Exception as e:
            logging.warning(f"Could not load config file: {e}")

    username_changed = False
    cookie_changed = False

    if pa_username:
        logging.info("Using configured username.")
    else:
        pa_username = input("Enter your PlayerAuctions username: ").strip()
        username_changed = True
        
    if not pa_username:
        logging.error("Username cannot be empty. Exiting.")
        return
        
    for offer in offers:
        offer["offerDesc"] = offer["offerDesc"].replace(
            "{STORE_URL_PLACEHOLDER}",
            f"https://www.playerauctions.com/store/{pa_username}/"
        )
    
    if live_cookie:
        logging.info("Using configured cookie string.")
    else:
        live_cookie = input("Paste your complete cookie string and press Enter: ").strip()
        cookie_changed = True
    
    if not live_cookie:
        logging.error("Cookie string cannot be empty. Exiting.")
        return

    if username_changed or cookie_changed:
        save_config(
            username=pa_username if username_changed else None,
            cookie=live_cookie if cookie_changed else None
        )
        logging.info(f"Saved new credentials to {CONFIG_FILE}.")

    headers = {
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

    logging.info(f"Starting bulk creation for {len(offers)} offers from '{source_file}'...")
    
    # 30-second timeout ensures the initial TLS handshake has plenty of time
    async with httpx.AsyncClient(timeout=30.0) as client:
        rejected = 0
        for index, offer in enumerate(offers):
            mark_pending(offer["_source_row"])
            try:
                success = await post_offer(client, headers, offer)
            except SubmissionHalt:
                clear_pending()
                sys.exit(1)
            except AmbiguousSubmissionError as e:
                logging.error(str(e))
                logging.error(f"Submission outcome is unknown. Check this offer in your account before retrying: '{PENDING_FILE}'.")
                sys.exit(1)

            if success:
                # Remove this offer from the temp file so it won't be retried on resume
                if not remove_from_temp_file(offer["_source_row"]):
                    logging.error(f"Could not save progress. Reconcile '{PENDING_FILE}' before restarting.")
                    sys.exit(1)
            else:
                rejected += 1
            clear_pending()
            
            if index < len(offers) - 1:
                logging.info(f"Enforcing 5-second rate-limit buffer... ({index + 1}/{len(offers)} completed)")
                await asyncio.sleep(5)
            
    if rejected:
        logging.warning(f"Submission pass finished with {rejected} rejected offer(s) still in '{TEMP_FILE}'.")
    else:
        logging.info("Bulk submission completed successfully.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.error(f"Interrupted. If '{PENDING_FILE}' exists, check whether that offer was created before restarting.")
        sys.exit(130)
