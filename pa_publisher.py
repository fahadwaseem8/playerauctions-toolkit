import asyncio
# pyrefly: ignore [missing-import]
import httpx
import logging
import random
import sys
import os

# --- LOGGING CONFIGURATION ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("offers.log"), 
        logging.StreamHandler()             
    ]
)

# --- SCRIPT CONFIGURATION ---
ENDPOINT = "https://offer-api.playerauctions.com/api/offers/powerleveling"
# You can hardcode your cookie here, or leave it blank to be prompted in the terminal
COOKIE = "" 
FILE_NAME = "offers.txt"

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

SIMPLE_DESC = """
<div style="font-family: 'Segoe UI', Helvetica, Arial, sans-serif; color: #D1D5E6; background-color: #242B3A; text-align: left; padding: 20px; border-radius: 12px; max-width: 1000px; margin: 0 auto;">

    <div style="display: flex; flex-wrap: wrap; gap: 16px; margin: 0 0 24px;">
        <div style="flex: 1 1 300px; box-sizing: border-box; padding: 20px; border: 1px solid #2F394D; background: #131720; border-radius: 8px;">
            <div style="font-size: 14pt; font-weight: bold; color: #FFFFFF; margin-bottom: 12px;">Trust &amp; Safety</div>
            <div style="font-size: 11pt; line-height: 1.6;">
                &bull; Pokémon GO Booster since 2022<br>
                &bull; 100+ successful orders on PlayerAuctions<br>
                &bull; 99%+ positive rating<br>
                &bull; Your safety is my top priority
            </div>
        </div>

        <div style="flex: 1 1 300px; box-sizing: border-box; padding: 20px; border: 1px solid #2F394D; background: #131720; border-radius: 8px;">
            <div style="font-size: 14pt; font-weight: bold; color: #FFFFFF; margin-bottom: 12px;">Login Information</div>
            <div style="font-size: 11pt; line-height: 1.6;">
                &bull; <strong>All login methods supported EXCEPT Apple ID.</strong><br>
                &bull; If you use Apple ID, please go to Settings &rarr; Account &rarr; Link Google / Facebook / PTC to enable alternative logins.
            </div>
        </div>

        <div style="flex: 1 1 300px; box-sizing: border-box; padding: 20px; border: 1px solid #2F394D; background: #131720; border-radius: 8px;">
            <div style="font-size: 14pt; font-weight: bold; color: #FFFFFF; margin-bottom: 12px;">Bundles &amp; Pre-orders</div>
            <div style="font-size: 11pt; line-height: 1.6;">
                &bull; Pre-ordering locks in your price and guarantees priority.<br>
                &bull; Multiple services can be bundled and completed simultaneously.<br>
                &bull; Contact me for custom package discounts!
            </div>
        </div>
    </div>

    <div style="box-sizing: border-box; margin: 0 0 24px; padding: 20px; border: 1px solid #2F394D; background: #1B212D; border-radius: 8px; text-align: center;">
        <div style="font-size: 14pt; font-weight: bold; color: #FFFFFF; margin-bottom: 8px;">Full Service Catalog</div>
        <div style="font-size: 11pt; color: #A8B2CC;">
            Use the categories below to browse my full range of services. If you are unsure which offer fits your request, simply send me a message!
        </div>
    </div>

    <div style="margin: 0 0 24px; padding: 24px; border: 1px solid #2F394D; background: #1B212D; border-radius: 8px;">
        <h3 style="margin: 0 0 16px; color: #4DB8FF; font-size: 16pt;">Main Categories</h3>
        <div style="display: flex; flex-wrap: wrap; gap: 16px;">
            
            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DB8FF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Daily Farming &mdash; Catches</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Regular, Shiny, Hundo and Shundo catches. Great for EXP, Stardust, and Candy.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DB8FF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Raiding Offers</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Tier 1, 3, Legendary, Mega, Mythical, Elite and event raids.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DB8FF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Stardust Farming</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Fast and cost-effective methods to accumulate massive amounts of Stardust.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DB8FF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Shadow Pok&eacute;mon &amp; Rockets</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Shadow catches, Grunt/Leader battles, and Rocket-related farming.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DB8FF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Experience Grind</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Targeted runs for fast and efficient player level progression.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DB8FF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Dynamax Services</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Max Battles, events, and all Dynamax/Gigantamax needs.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DB8FF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Bag Refill &amp; Item Farming</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Restocking Pok&eacute; Balls, potions, revives, and berries.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DB8FF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Events &amp; Limited Time Offers</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Go Fests, Go Tours, Go Wild Areas, City Safari, and Community Days.</span>
            </div>

        </div>
    </div>

    <div style="margin: 0 0 24px; padding: 24px; border: 1px solid #2F394D; background: #1B212D; border-radius: 8px;">
        <h3 style="margin: 0 0 16px; color: #4DFFB8; font-size: 16pt;">Trade Services</h3>
        <div style="display: flex; flex-wrap: wrap; gap: 16px;">
            
            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DFFB8; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Specific Pok&eacute;mon</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Message me with your specific request.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DFFB8; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Trade Bundles</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Multiple Pok&eacute;mon grouped into one discounted offer.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DFFB8; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Legendary &amp; Shiny Trades</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Rare shiny variants and legendary unlocks.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #4DFFB8; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Exclusive Encounters</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Mewtwo, Rayquaza, and Galarian Birds (Articuno, Zapdos, Moltres).</span>
            </div>

        </div>
    </div>

    <div style="margin: 0 0 24px; padding: 24px; border: 1px solid #2F394D; background: #1B212D; border-radius: 8px;">
        <h3 style="margin: 0 0 16px; color: #B84DFF; font-size: 16pt;">Specialized Hunting &amp; Services</h3>
        <div style="display: flex; flex-wrap: wrap; gap: 16px;">
            
            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #B84DFF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Mystery Boxes</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Meltan Box unlocking.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #B84DFF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Zygarde Cells &amp; Level Reqs</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Cell gathering and complex tasks for account leveling.</span>
            </div>

            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #B84DFF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Hard-to-Find Captures</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Regionals, Lake Trio, Ditto, Vivillon patterns, and Stamp Rally Pikachu.</span>
            </div>
            
            <div style="flex: 1 1 300px; padding: 16px; border-left: 3px solid #B84DFF; background: #131720; border-radius: 6px;">
                <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Hundo, Shundo &amp; PvP IVs</span>
                <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Targeted hunts for perfect stats with optional unique-only settings.</span>
            </div>

        </div>
    </div>

    <div style="margin: 0 0 24px; padding: 24px; border: 1px solid #2F394D; background: #1B212D; border-radius: 8px;">
        <h3 style="margin: 0 0 16px; color: #FFD700; font-size: 16pt;">Ready Accounts</h3>
        <div style="display: block; padding: 16px; border-left: 3px solid #FFD700; background: #131720; border-radius: 6px;">
            <span style="display: block; font-size: 12.5pt; font-weight: bold; color: #FFFFFF; margin-bottom: 6px;">Browse All Accounts</span>
            <span style="display: block; font-size: 10.5pt; color: #A8B2CC; line-height: 1.4;">Search my store for ready-to-play accounts tailored for different goals, budgets, and playstyles.</span>
        </div>
    </div>

    <div style="padding: 20px; text-align: center; background: #131720; border-radius: 8px; border: 1px solid #2F394D;">
        <div style="font-size: 14pt; font-weight: bold; color: #FFFFFF; margin-bottom: 8px;">Got Questions or Special Requests?</div>
        <div style="font-size: 11pt; color: #A8B2CC;">
            I am always ready to help you construct a custom order. <a href="https://www.playerauctions.com/store/anasw866/" style="color: #4DB8FF; text-decoration: none; font-weight: bold;"><br>Send me a message directly through PlayerAuctions anytime!</a>
        </div>
    </div>

</div>
"""

# --- READ OFFERS FROM TEXT FILE ---
OFFERS = []
if not os.path.exists(FILE_NAME):
    logging.error(f"Critical: '{FILE_NAME}' not found in the current directory.")
    sys.exit(1)

with open(FILE_NAME, "r", encoding="utf-8") as file:
    for line_number, line in enumerate(file, 1):
        line = line.strip()
        
        if not line:
            continue
            
        parts = line.split("|")
        
        # We expect at least Title | Price | Category
        if len(parts) >= 3:
            category_str = parts[-1].strip()     # Absolute last item
            price_str = parts[-2].strip()        # Second to last item
            title = "|".join(parts[:-2]).strip() # Everything else becomes the title
            
            # 1. Parse & Validate Price (Supports decimals)
            try:
                price = round(float(price_str), 2)
                
                if price < 5.00:
                    logging.error(f"CRITICAL ERROR on Line {line_number}: Price is ${price:.2f}. PlayerAuctions requires a minimum of $5.00.")
                    logging.error("Please fix your offers.txt file and restart the script.")
                    sys.exit(1)
            except ValueError:
                logging.error(f"CRITICAL ERROR on Line {line_number}: '{price_str}' is not a valid number for the price.")
                logging.error("Please fix your offers.txt file and restart the script.")
                sys.exit(1)
                
            # 2. Validate Category ID
            if category_str not in CATEGORY_IDS:
                logging.error(f"CRITICAL ERROR on Line {line_number}: Unknown category '{category_str}'.")
                logging.error(f"Valid categories are: {', '.join(CATEGORY_IDS.keys())}")
                logging.error("Please fix your offers.txt file and restart the script.")
                sys.exit(1)
            
            parent_item_id = CATEGORY_IDS[category_str]
                
        else:
            # Reject if the line does not have both a price and a category
            logging.error(f"CRITICAL ERROR on Line {line_number}: Missing price or category separator ('|').")
            logging.error("Format must be: Title | Price | Category")
            logging.error("Please fix your offers.txt file and restart the script.")
            sys.exit(1)
            
        offer = {
            "offerId": None,
            "gameId": 7464,
            "title": title,
            "offerDesc": SIMPLE_DESC,
            "offerDuration": 30,
            "agreeCheck": True,
            "price": price, 
            "totalUnit": 1,
            "parentItemId": parent_item_id, 
            "itemId": "",
            "actionType": ""
        }
        OFFERS.append(offer)

random.shuffle(OFFERS)
logging.info(f"Loaded {len(OFFERS)} offers from '{FILE_NAME}' in randomized order.")

async def post_offer(client: httpx.AsyncClient, headers: dict, offer: dict):
    title_short = offer.get('title')[:15]
    try:
        response = await client.post(ENDPOINT, headers=headers, json=offer)
        response.raise_for_status()
        
        resp_data = response.json()
        
        # --- AUTO-HALT LOGIC FOR PA RATE LIMITS ---
        if resp_data.get("message") == "Request too many times.":
            logging.error("CRITICAL: Macro Rate Limit (Hourly/Daily) reached!")
            logging.error("The server is blocking further actions. Aborting script to protect account.")
            sys.exit(1)
        
        if resp_data.get("isSuccess"):
            logging.info(f"Success: {title_short}... | Offer ID: {resp_data.get('data', {}).get('offerId')} | Price: ${offer.get('price'):.2f}")
        else:
            logging.warning(f"Rejected: {title_short}... | Message: {resp_data.get('message')}")
        return resp_data
        
    except httpx.HTTPStatusError as e:
        # --- NEW 401 AUTO-HALT FOR EXPIRED SESSIONS ---
        if e.response.status_code == 401:
            logging.error(f"CRITICAL: 401 Unauthorized on '{title_short}...'.")
            logging.error("Your API session cookie has expired or rotated.")
            logging.error("Grab a fresh cookie string from your browser's Network tab and restart.")
            sys.exit(1)
            
        logging.error(f"HTTP Error for '{title_short}...': {e.response.status_code} - {e.response.text}")
    except httpx.RequestError as e:
        # Better logging for network drops/timeouts
        logging.error(f"Network Error for '{title_short}...': {type(e).__name__} while requesting {e.request.url}")
    except Exception as e:
        logging.error(f"Unexpected Failure for '{title_short}...': {type(e).__name__} - {str(e)}")

async def main():
    print("--- PlayerAuctions Bulk Offers Production Script ---")
    
    if not OFFERS:
        logging.error(f"No valid offers found in '{FILE_NAME}'. Exiting.")
        return
    
    live_cookie = COOKIE.strip()
    if live_cookie:
        logging.info("Using cookie string configured in script code.")
    else:
        live_cookie = input("Paste your complete cookie string and press Enter: ").strip()
    
    if not live_cookie:
        logging.error("Cookie string cannot be empty. Exiting.")
        return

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

    logging.info(f"Starting bulk creation for {len(OFFERS)} offers found in '{FILE_NAME}'...")
    
    # 30-second timeout ensures the initial TLS handshake has plenty of time
    async with httpx.AsyncClient(timeout=30.0) as client:
        for index, offer in enumerate(OFFERS):
            await post_offer(client, headers, offer)
            
            if index < len(OFFERS) - 1:
                logging.info(f"Enforcing 6-second rate-limit buffer... ({index + 1}/{len(OFFERS)} completed)")
                await asyncio.sleep(6)
            
    logging.info("Bulk submission completed successfully.")

if __name__ == "__main__":
    asyncio.run(main())