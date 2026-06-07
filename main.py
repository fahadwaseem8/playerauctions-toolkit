import asyncio
# pyrefly: ignore [missing-import]
import httpx
import logging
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

SIMPLE_DESC = (
    "<p>📦 Pok&eacute;mon GO Service Overview<br /><br />⚡ Quick Delivery<br /><br />Delivery starts as soon as possible after your order &mdash; subject to server stability.<br /><br />🔐 Safest Service Possible<br /><br />We prioritize account security and use trusted methods only&mdash;no shortcuts, no third-party risks.<br /><br />📩 How to Start<br /><br />Place your order ➤ Message us via PA Chat ➤ We begin instantly!<br />💬 Available 24/7 for communication.<br /><br />🛍 Services We Offer<br /><br />&bull; Item Farming<br />&bull; Leveling<br />&bull; Pok&eacute;mon Catching<br />&bull; Trading<br />&bull; Stardust Farming<br />&bull; Custom Orders available!<br /><br />🚫 We Don&rsquo;t Offer<br /><br />❌ Pok&eacute;Coins<br />❌ Go Battle League Orders<br />✅ Everything else is available &mdash; no matter how rare, grindy, or complex the task is. Just ask!<br /><br />👥 Who We Are<br /><br />A top-tier team with 8+ years of experience in Pok&eacute;mon GO.<br />We focus on quality, professionalism, and fair prices.<br /><br />📜 Our Rules<br /><br />&bull; Only the best boosters assigned<br />&bull; 100% safe &amp; secure<br />&bull; Legitimate, careful play<br />&bull; We always resolve issues<br /><br />🕒 24/7 Availability<br /><br />Message us anytime on PA chat!<br />Friendly support + Fast delivery = Best experience 🔥<br /><br />💸 Discounts &amp; Loyalty Perks<br /><br />Returning customers get exclusive deals and loyalty discounts.<br />Stay with us for unbeatable offers!<br /><br />📦 About Your Order &ndash; Pok&eacute;mon Catching (4,500 Catches)<br /><br />🔥 One of the cheapest and fastest catching services on PlayerAuctions!<br /><br />🎯 We&rsquo;ll log in to your account and begin catching Pok&eacute;mon + spinning Pok&eacute;Stops at high speed &mdash; over 20&ndash;30 catches per minute!<br /><br />🕒 After login and a 2-hour cooldown, the service takes approximately 8&ndash;12 hours, depending on wild spawns and luck.<br /><br />💥 This service offers incredible progress in:<br />&bull; Stardust<br />&bull; XP<br />&bull; Medals (Type, Pok&eacute;Stop, Catch count)<br />&bull; Tasks<br />&bull; Plus chances to snag Shinies and IV100 Pok&eacute;mon &mdash; all will be kept on your account!<br /><br />🔐 Account Login Required to complete the order.</p>"
)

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