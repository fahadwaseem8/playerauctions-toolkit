import asyncio
import httpx
import logging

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

SIMPLE_DESC = (
    "<p><b>Pokémon GO Service Overview</b><br>"
    "Delivery starts as soon as possible after payment confirmation.<br>"
    "100% safe and manual delivery by experienced players.<br>"
    "Please drop a message in chat right after ordering.</p>"
)

# Dynamically generate your 10 production offers
OFFERS = []
for i in range(1, 11): 
    offer = {
        "offerId": None,
        "gameId": 7464,
        "title": f"{i}x Raids : Full Raid Marathon : Any Legendary Any Mega Any Shadow | Raid Passes NOT Included",
        "offerDesc": SIMPLE_DESC,
        "offerDuration": 30,
        "agreeCheck": True,
        "price": 10 + i, 
        "totalUnit": 1,
        "parentItemId": 4615,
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
        if resp_data.get("isSuccess"):
            logging.info(f"Success: {title_short}... | Offer ID: {resp_data.get('data', {}).get('offerId')}")
        else:
            logging.warning(f"Rejected: {title_short}... | Message: {resp_data.get('message')}")
        return resp_data
        
    except httpx.HTTPStatusError as e:
        logging.error(f"HTTP Error for '{title_short}...': {e.response.status_code} - {e.response.text}")
    except Exception as e:
        logging.error(f"Request Failure for '{title_short}...': {str(e)}")

async def main():
    print("--- PlayerAuctions Bulk Offers Production Script ---")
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

    logging.info(f"Starting bulk creation for {len(OFFERS)} offers...")
    
    async with httpx.AsyncClient() as client:
        for index, offer in enumerate(OFFERS):
            await post_offer(client, headers, offer)
            
            # Sleep after every offer except the last one
            if index < len(OFFERS) - 1:
                logging.info("Enforcing 6-second rate-limit buffer...")
                await asyncio.sleep(6)
            
    logging.info("Bulk submission completed successfully.")

if __name__ == "__main__":
    asyncio.run(main())