import asyncio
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
FILE_NAME = DATA_DIR / "offers.txt"
TEMP_FILE = COOKIE_RUNTIME_DIR / "offers_remaining.txt"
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

# --- HELPER: Parse a raw line from a text file into an offer dict ---
def parse_offer_line(raw_line: str, line_number: int, source_file: str) -> dict:
    """Parses a pipe-separated offer line and returns a validated offer dict.
    Raises SystemExit on any validation error."""
    parts = raw_line.split("|")

    if len(parts) >= 3:
        category_str = parts[-1].strip()
        price_str = parts[-2].strip()
        title = "|".join(parts[:-2]).strip()
        
        # 0. Validate Title Format
        # PlayerAuctions titles reject non-ASCII characters (like en-dashes '–') and some symbols like '+'
        if not title.isascii():
            logging.error(f"CRITICAL ERROR in '{source_file}' on Line {line_number}: Title format error.")
            logging.error(f"Title contains non-ASCII characters (e.g., special dashes '–', smart quotes, emojis): '{title}'")
            logging.error("Please replace them with standard keyboard characters (like regular hyphens '-') and restart.")
            sys.exit(1)
            
        if '+' in title:
            logging.error(f"CRITICAL ERROR in '{source_file}' on Line {line_number}: Title format error.")
            logging.error(f"Title contains the restricted '+' symbol: '{title}'")
            logging.error("Please spell out 'Plus' or use '&' or 'and' instead, then restart.")
            sys.exit(1)

        # 1. Parse & Validate Price (Supports decimals)
        try:
            price = round(float(price_str), 2)
            if price < 5.00:
                logging.error(f"CRITICAL ERROR in '{source_file}' on Line {line_number}: Price is ${price:.2f}. PlayerAuctions requires a minimum of $5.00.")
                logging.error(f"Please fix your {source_file} file and restart the script.")
                sys.exit(1)
        except ValueError:
            logging.error(f"CRITICAL ERROR in '{source_file}' on Line {line_number}: '{price_str}' is not a valid number for the price.")
            logging.error(f"Please fix your {source_file} file and restart the script.")
            sys.exit(1)

        # 2. Validate Category ID
        if category_str not in CATEGORY_IDS:
            logging.error(f"CRITICAL ERROR in '{source_file}' on Line {line_number}: Unknown category '{category_str}'.")
            logging.error(f"Valid categories are: {', '.join(CATEGORY_IDS.keys())}")
            logging.error(f"Please fix your {source_file} file and restart the script.")
            sys.exit(1)

        parent_item_id = CATEGORY_IDS[category_str]
    else:
        logging.error(f"CRITICAL ERROR in '{source_file}' on Line {line_number}: Missing price or category separator ('|').")
        logging.error("Format must be: Title | Price | Category")
        logging.error(f"Please fix your {source_file} file and restart the script.")
        sys.exit(1)

    return {
        "offerId": None,
        "gameId": 7464,
        "title": title,
        "offerDesc": SIMPLE_DESC,
        "offerDuration": 30,
        "agreeCheck": True,
        "price": price,
        "totalUnit": TOTAL_UNIT,
        "parentItemId": parent_item_id,
        "itemId": "",
        "actionType": "",
        "_raw_line": raw_line  # Internal field — used to remove the line from temp file after success
    }


# --- HELPER: Remove a successfully uploaded offer from the temp file ---
def remove_from_temp_file(raw_line: str):
    """Deletes the first matching line from TEMP_FILE. Called after every successful upload."""
    try:
        with open(TEMP_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # Remove first exact match (raw_line was stored without trailing newline)
        updated = []
        removed = False
        for line in lines:
            if not removed and line.rstrip("\n\r") == raw_line:
                removed = True  # Skip (delete) this one entry
            else:
                updated.append(line)

        if not removed:
            logging.warning(f"Could not find offer line in '{TEMP_FILE}' for removal — it may have already been removed.")
            return

        if updated:
            with open(TEMP_FILE, "w", encoding="utf-8") as f:
                f.writelines(updated)
        else:
            # All offers done — clean up the temp file
            os.remove(TEMP_FILE)
            logging.info(f"All offers uploaded. Temp file '{TEMP_FILE}' removed.")

    except Exception as e:
        logging.error(f"Failed to update '{TEMP_FILE}': {type(e).__name__} - {str(e)}")


# --- READ OFFERS FROM FILE (resume from temp or start fresh) ---
OFFERS = []

if os.path.exists(TEMP_FILE):
    # Resume from a previous interrupted session
    logging.info(f"Found existing '{TEMP_FILE}'. Resuming from previous session...")
    source_file = TEMP_FILE
    resume_mode = True
else:
    # Fresh start — validate offers.txt and copy it shuffled into the temp file
    if not os.path.exists(FILE_NAME):
        logging.error(f"Critical: '{FILE_NAME}' not found.")
        sys.exit(1)
    source_file = FILE_NAME
    resume_mode = False

with open(source_file, "r", encoding="utf-8") as file:
    for line_number, line in enumerate(file, 1):
        raw_line = line.strip()
        if not raw_line:
            continue
        offer = parse_offer_line(raw_line, line_number, source_file)
        OFFERS.append(offer)

if not resume_mode:
    # Shuffle first, then write the shuffled order to the temp file
    random.shuffle(OFFERS)
    logging.info(f"Loaded {len(OFFERS)} offers from '{FILE_NAME}' in randomized order.")
    try:
        with open(TEMP_FILE, "w", encoding="utf-8") as f:
            for offer in OFFERS:
                f.write(offer["_raw_line"] + "\n")
        logging.info(f"Shuffled queue saved to '{TEMP_FILE}'. Progress will be tracked here.")
    except Exception as e:
        logging.error(f"Failed to create temp file '{TEMP_FILE}': {type(e).__name__} - {str(e)}")
        sys.exit(1)
else:
    logging.info(f"Resuming with {len(OFFERS)} remaining offers from '{TEMP_FILE}'.")

async def refresh_token(client: httpx.AsyncClient, headers: dict) -> bool:
    """Attempt to refresh the authentication tokens."""
    refresh_url = "https://account-api.playerauctions.com/api/SignIn/RefreshToken"
    refresh_headers = headers.copy()
    refresh_headers["Host"] = "account-api.playerauctions.com"
    refresh_headers["Origin"] = "https://www.playerauctions.com"
    
    try:
        logging.info("Attempting to refresh session token...")
        response = await client.post(refresh_url, headers=refresh_headers)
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
    payload = {k: v for k, v in offer.items() if k != "_raw_line"}
    try:
        response = await client.post(ENDPOINT, headers=headers, json=payload)
        response.raise_for_status()
        
        resp_data = response.json()
        
        # --- AUTO-HALT LOGIC FOR PA RATE LIMITS ---
        if resp_data.get("message") == "Request too many times.":
            logging.error("CRITICAL: Macro Rate Limit (Hourly/Daily) reached!")
            logging.error(f"Remaining offers are saved in '{TEMP_FILE}'. Re-run the script after an hour to resume.")
            logging.error("The server is blocking further actions. Aborting script to protect account.")
            sys.exit(1)
        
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
            sys.exit(1)
            
        logging.error(f"HTTP Error for '{title_short}...': {e.response.status_code} - {e.response.text}")
    except httpx.RequestError as e:
        # Better logging for network drops/timeouts
        logging.error(f"Network Error for '{title_short}...': {type(e).__name__} while requesting {e.request.url}")
    except Exception as e:
        logging.error(f"Unexpected Failure for '{title_short}...': {type(e).__name__} - {str(e)}")
    return False

async def main():
    print("--- PlayerAuctions Bulk Offers Production Script ---")
    
    if not OFFERS:
        logging.error(f"No valid offers found in '{FILE_NAME}'. Exiting.")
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
        
    for offer in OFFERS:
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

    source_label = TEMP_FILE if resume_mode else FILE_NAME
    logging.info(f"Starting bulk creation for {len(OFFERS)} offers from '{source_label}'...")
    
    # 30-second timeout ensures the initial TLS handshake has plenty of time
    async with httpx.AsyncClient(timeout=30.0) as client:
        for index, offer in enumerate(OFFERS):
            success = await post_offer(client, headers, offer)

            if success:
                # Remove this offer from the temp file so it won't be retried on resume
                remove_from_temp_file(offer["_raw_line"])
            
            if index < len(OFFERS) - 1:
                logging.info(f"Enforcing 5-second rate-limit buffer... ({index + 1}/{len(OFFERS)} completed)")
                await asyncio.sleep(5)
            
    logging.info("Bulk submission completed successfully.")

if __name__ == "__main__":
    asyncio.run(main())
