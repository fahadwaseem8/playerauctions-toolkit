import csv
import time
from curl_cffi import requests
from bs4 import BeautifulSoup
import logging
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
RUNTIME_DIR = ROOT_DIR / "runtime"
DATA_DIR.mkdir(parents=True, exist_ok=True)
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

# --- LOGGING CONFIGURATION ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(RUNTIME_DIR / "scraper.log", encoding="utf-8"),
        logging.StreamHandler()             
    ]
)

OUTPUT_FILE = DATA_DIR / "offers.csv"

# Normalization map to match your publisher script's exact CATEGORY_IDS keys
CATEGORY_MAP = {
    "PokeCoins Farming": "Pokecoin Farming",
    "Pokecoin Farming": "Pokecoin Farming",
    "Pokemon Catching": "Pokemon Catching",
    "Item Farming": "Item Farming",
    "Pokemon Trading": "Pokemon Trading",
    "Levelling": "Levelling",
    "Powerleveling": "Powerleveling",
    "Shundo Farming": "Shundo Farming",
    "Stardust Farming": "Stardust Farming",
    "Custom Offer": "Custom Offer"
}

def scrape_entire_store(username: str):
    # Dynamically inject the requested username into the target URL
    base_url = f"https://www.playerauctions.com/store/{username}/?producttype=Boosting"
    
    page_index = 1
    all_scraped_offers = []
    
    logging.info(f"Starting global store compilation for '{username}'...")
    
    while True:
        target_url = f"{base_url}&PageIndex={page_index}"
        logging.info(f"Fetching Page {page_index}: {target_url}")
        
        try:
            response = requests.get(
                target_url, 
                impersonate="chrome", 
                timeout=30
            )
            
            if response.status_code != 200:
                logging.error(f"Failed to fetch page {page_index}. Status: {response.status_code}")
                # If page 1 throws a 404, the user likely doesn't exist
                if response.status_code == 404 and page_index == 1:
                    logging.error("Double-check the username. Store not found.")
                break
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            page_title = soup.title.text.strip() if soup.title else "Unknown Title"
            if "Just a moment" in page_title or "Cloudflare" in page_title:
                logging.error(f"CRITICAL: Hit Cloudflare Captcha wall on page {page_index}.")
                break
            
            offer_cards = soup.find_all('div', class_='offer-item')
            
            if not offer_cards:
                logging.info(f"Page {page_index} returned 0 offers. End of storefront reached successfully.")
                break
                
            page_offers_count = 0
            
            for card in offer_cards:
                # 1. Extract Title
                title_element = card.find('div', class_='offer-title')
                if not title_element:
                    continue
                    
                title_link = title_element.find('a', class_='txt-hot')
                title = title_link.text.replace(",", "").strip() if title_link else "Unknown Title"
                
                # 2. Extract Category
                category_wrap = title_element.find('div', class_='item-search-wrap')
                scraped_category = "Unknown Category"
                if category_wrap:
                    category_link = category_wrap.find('a')
                    if category_link:
                        scraped_category = category_link.text.strip()
                
                # Normalize the category name for uploader compatibility
                category = CATEGORY_MAP.get(scraped_category, scraped_category)
                
                # 3. Extract Price
                price_element = card.find('div', class_='offer-price-tag')
                price = "N/A"
                if price_element:
                    price = price_element.text.replace('$', '').replace(',', '').strip()

                all_scraped_offers.append((title, price, category))
                page_offers_count += 1
                
            logging.info(f"Page {page_index} parsed. Found {page_offers_count} offers.")
            page_index += 1
            
            # 2-second rate-limit buffer between pages
            time.sleep(2)

        except Exception as e:
            logging.error(f"Error encountered on page {page_index}: {str(e)}")
            break
            
    logging.info(f"--- Scraping Finished ---")
    logging.info(f"Total Pages Processed: {page_index - 1}")
    logging.info(f"Total Unique Offers Found: {len(all_scraped_offers)}")
    
    if all_scraped_offers:
        logging.info(f"Writing dataset directly to '{OUTPUT_FILE}'...")
        
        try:
            save_scraped_offers(all_scraped_offers)
                    
            logging.info(f"Success! Saved all {len(all_scraped_offers)} entries to '{OUTPUT_FILE}'. Ready for publishing.")
            
        except Exception as e:
            logging.error(f"Failed to write data to file: {str(e)}")
    else:
        logging.warning("No offers found to export.")


def save_scraped_offers(offers):
    temporary_file = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=OUTPUT_FILE.parent,
        prefix=f"{OUTPUT_FILE.stem}.", suffix=".tmp", delete=False,
    )
    temporary_path = Path(temporary_file.name)
    try:
        with temporary_file:
            writer = csv.writer(temporary_file)
            writer.writerow(("title", "price", "category"))
            writer.writerows(offers)
        temporary_path.replace(OUTPUT_FILE)
    finally:
        temporary_path.unlink(missing_ok=True)


if __name__ == "__main__":
    print("--- PlayerAuctions Store Scraper ---")
    target_username = input("Enter the target store username (e.g., johndoe123): ").strip()
    
    if not target_username:
        logging.error("Username cannot be empty. Exiting.")
        sys.exit(1)
        
    scrape_entire_store(target_username)
