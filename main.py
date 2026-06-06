import asyncio
import httpx

# --- CONFIGURATION ---
ENDPOINT = "https://offer-api.playerauctions.com/api/offers/powerleveling"

# PASTE YOUR ENTIRE COOKIE STRING BELOW (Do not leave any "...")
MY_LIVE_COOKIE = "hl=en; iseu=%7B%22isEU%22%3Afalse%2C%22ip%22%3A%22139.135.32.79%22%2C%22countryCode%22%3A%22PK%22%2C%22isSC%22%3Afalse%7D; Production_logged_in=3972570; __cf_bm=pZkKDJzeyiw1yj9z_.HapKWbKYTbaQqCH36MmEBADis-1780767547.9092543-1.0.1.1-7wja.PovEhDlNYmf9RMEaTc5TzXzB635c.D3Oc1_rmSMq2W3y1y7mKudax45wsSBLGVA_h1f7jG3jFwWmx6Szq_il21tE4PXM1FlL30sLL7AuU9VJCRZF0pI5TFL6Q7V; _cfuvid=d9sTrFGV.p6w_3ZMsLgpCEECtMCxCXNWI.6PXLQHkZw-1780767547.9092543-1.0.1.1-5bQcALu3wfKk3Fq8MlV4y2aDxf1KtZESS20Fa04ZwwE; _gcl_au=1.1.1489836192.1780686249.158558793.1780767763.1780767763; Production_access_token=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzOTcyNTcwIiwic2lkIjoiNmEyNDVjMTYxZGI0MDgwNzQ3ZTFmMWU1IiwiaXNzIjoiaHR0cHM6Ly9hY2NvdW50LnBhLmNvbSIsImFjYyI6IkZyaXp6eTkiLCJjbGllbnRfaWQiOiJwYSIsInNjb3BlIjoicGEiLCJzdGF0dXMiOiIxIiwibmJmIjoxNzgwNzY3NzY2LCJleHAiOjE3ODA3Njk1NjYsImF1ZCI6Imh0dHBzOi8vYWNjb3VudC5wYS5jb20ifQ.dH51xoP6SCiVW1Tf_crgMjQyWRYK5EJb2lrGeoYW2BPsTYOm3NNIEjupd74EYbfaUR4K9MPg3FHOC9CKEamoGNF97vmf_B66LNRzXmMuzFl3c6QeG-QdzGTgiFTU-TNSr5zpbUamuTSkDa2edax6QRPnfayV5xfHYiHLe5U_ybHtgSz0-RKiLTUOfekWjJ1e8Pr_O-ExVBBr_Vde_teG-cacQ9xwfpjNqASqS2O09O936NAO8SUG06KvVOweSO2UZoHng6QzNm8LCQubntL1tohPT-PLNxkeWUMMpd2OURLMyPCD7_lENR7vNXjJlzZU1e4q5tYme4JnwGxvz3yKUujvPM7EDEV2gNlppSPQCBzCkqqrvewn5WEOa1lS0Crit49ymgirsYyznq29B3WS-yyrrR5Wi8i68OZxzcD6txAhpewsQU6RdYiI1-IYZAP4rgsc9i8p1l0aBvtPiFqmHb84bTvflA9aFyjij4CJuckpazVUbHbL-rN7d3hxaaoNQ3gB4ZjV2u2ScVEnrgJHdh_xkaBl0l-qm1ljnMlXy-si1vNSNixIOH4IjX-Nlb0z-BTuG83vUUU69g91jfBL6bdncaxJCI_T1tNQhOSmqhGQ7NRTbnteNSWoW7VKnM8mlNcGLUTPo-7-wUSPb16edTj3ZQ-jUnXL3CN2E1wZZq4; Production_refresh_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzOTcyNTcwIiwic2lkIjoiNmEyNDVjMTYxZGI0MDgwNzQ3ZTFmMWU1IiwiaXNzIjoiaHR0cHM6Ly9hY2NvdW50LnBhLmNvbSIsImFjYyI6IkZyaXp6eTkiLCJjbGllbnRfaWQiOiJwYSIsInNjb3BlIjoicGEiLCJzdGF0dXMiOiIxIiwibmJmIjoxNzgwNzY3NzY2LCJleHAiOjE3ODA4NTQxNjYsImF1ZCI6WyJodHRwczovL2FjY291bnQucGEuY29tIiwiaHR0cHM6Ly9hY2NvdW50LnBhLmNvbSJdLCJpYXQiOjE3ODA3Njc3NjZ9.WUZWOk4oiyx2lKjj_qnFmUI4vJUZnlx22T-vvWjyhs4; memberId=3972570"

HEADERS = {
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
    "Cookie": MY_LIVE_COOKIE
}

SIMPLE_DESC = (
    "<p><b>Pokémon GO Service Overview</b><br>"
    "Delivery starts as soon as possible after payment confirmation.<br>"
    "100% safe and manual delivery by experienced players.<br>"
    "Please drop a message in chat right after ordering.</p>"
)

OFFERS = [
    {
        "offerId": None,
        "gameId": 7464,
        "title": "100x Raids : Full Raid Marathon : Any Legendary Any Mega Any Shadow | Raid Passes NOT Included",
        "offerDesc": SIMPLE_DESC,
        "offerDuration": 30,
        "agreeCheck": True,
        "price": 20,
        "totalUnit": 1,
        "parentItemId": 4615,
        "itemId": "",
        "actionType": ""
    },
    {
        "offerId": None,
        "gameId": 7464,
        "title": "50x Raids : Half Raid Marathon : Any Legendary Any Mega Any Shadow | Raid Passes NOT Included",
        "offerDesc": SIMPLE_DESC,
        "offerDuration": 30,
        "agreeCheck": True,
        "price": 11,
        "totalUnit": 1,
        "parentItemId": 4615,
        "itemId": "",
        "actionType": ""
    }
]

async def post_offer(client: httpx.AsyncClient, offer: dict):
    try:
        response = await client.post(ENDPOINT, headers=HEADERS, json=offer)
        response.raise_for_status()
        
        print(f"Success: Title '{offer.get('title')[:30]}...' posted. Status: {response.status_code}")
        return response.json()
        
    except httpx.HTTPStatusError as e:
        print(f"HTTP Error for '{offer.get('title')[:30]}...': {e.response.status_code} - {e.response.text}")
    except Exception as e:
        print(f"Request Failure for '{offer.get('title')[:30]}...': {str(e)}")

async def main():
    print(f"Initializing bulk creation for {len(OFFERS)} powerleveling offers...\n")
    
    async with httpx.AsyncClient() as client:
        tasks = [post_offer(client, offer) for offer in OFFERS]
        await asyncio.gather(*tasks)
        
    print("\nBulk submission completed.")

if __name__ == "__main__":
    # The deprecated WindowsSelector lines have been completely removed
    asyncio.run(main())
