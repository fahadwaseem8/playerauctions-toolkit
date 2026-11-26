import asyncio
import hashlib
import hmac
import json
import logging
import sys
import time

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
    setup_logging,
)


API_BASE_URL = "https://seller-api.playerauctions.com"
API_RUNTIME_DIR = ROOT_DIR / "runtime" / "api"
BATCH = OfferBatch(API_RUNTIME_DIR)
CREATE_OFFER_PATH = "/api/v1/offers/powerleveling"


class SellerAPI:
    def __init__(self, client, api_key, secret):
        self.client = client
        self.api_key = api_key
        self.secret = secret

    async def request(self, method, path, payload=None):
        body = b""
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
        timestamp = str(int(time.time()))
        signed_bytes = (self.api_key + timestamp).encode("utf-8") + body
        signature = hmac.new(self.secret.encode("utf-8"), signed_bytes, hashlib.sha256).hexdigest()
        headers = {
            "Accept": "application/json",
            "X-PA-API-KEY": self.api_key,
            "X-PA-TIMESTAMP": timestamp,
            "X-PA-SIGN": signature,
        }
        if payload is not None:
            headers["Content-Type"] = "application/json"

        uncertain_response = AmbiguousSubmissionError if method == "POST" else SubmissionHalt
        try:
            response = await asyncio.wait_for(
                self.client.request(method, path, headers=headers, content=body),
                timeout=REQUEST_DEADLINE_SECONDS,
            )
        except (asyncio.TimeoutError, httpx.RequestError) as exc:
            raise uncertain_response(f"{method} {path} failed ({type(exc).__name__}).") from exc

        status = response.status_code
        if status == 429:
            raise SubmissionHalt("The Seller API rate limit was reached. Retry after the limit resets.")
        if status == 408 or status >= 500 or response.is_redirect:
            raise uncertain_response(f"{method} {path} returned HTTP {status}.")

        try:
            result = response.json()
        except ValueError:
            result = None
        code = result.get("code") if isinstance(result, dict) else None
        if response.is_success and type(code) is not int:
            raise uncertain_response(f"{method} {path} returned an invalid Seller API response.")

        if not response.is_success or code != 10000:
            detail = f"{method} {path} failed with HTTP {status}"
            if type(code) is int:
                detail += f" and Seller API code {code}"
                message = str(result.get("message") or "")
                for value in (self.api_key, self.secret, signature):
                    message = message.replace(value, "[redacted]")
                request_id = result.get("requestId")
                if message:
                    detail += f". {message}"
                if request_id:
                    detail += f" (request {request_id})"
            error = uncertain_response if type(code) is int and 50000 <= code < 60000 else SubmissionHalt
            raise error(detail)
        return result.get("data")

    async def validate_categories(self, offers):
        await self.request("GET", "/api/v1/offers/creation-prevalidation")
        games = await self.request("GET", "/api/v1/games")
        if not isinstance(games, list):
            raise SubmissionHalt("The Seller API returned an invalid game catalog.")
        game = next((entry for entry in games if isinstance(entry, dict) and entry.get("gameId") == GAME_ID), {})
        product_types = [item.strip().lower() for item in str(game.get("productType", "")).split(",")]
        if "powerleveling" not in product_types:
            raise SubmissionHalt(f"The Seller API game catalog does not list boosting for game {GAME_ID}.")

        categories = await self.request("GET", f"/api/v1/games/{GAME_ID}/powerleveling/categories")
        if not isinstance(categories, list):
            raise SubmissionHalt("The Seller API returned an invalid boosting category list.")
        by_id = {
            category["id"]: category for category in categories
            if isinstance(category, dict) and type(category.get("id")) is int
        }
        for offer in offers:
            category = by_id.get(offer.category_id)
            if not category or category.get("parentId") != 0:
                raise SubmissionHalt(f"The Seller API category list has no top-level category for '{offer.source_row[2]}'.")
            if category.get("subCategorys"):
                raise SubmissionHalt(f"The Seller API requires a subcategory for '{offer.source_row[2]}'.")

    async def create_offer(self, offer, description):
        payload = {
            "gameId": GAME_ID,
            "title": offer.title,
            "offerDesc": description,
            "offerDuration": OFFER_DURATION_DAYS,
            "agreeCheck": True,
            "price": offer.price,
            "totalUnit": TOTAL_UNIT,
            "parentItemId": offer.category_id,
        }
        result = await self.request("POST", CREATE_OFFER_PATH, payload)
        offer_id = result.get("offerId") if isinstance(result, dict) else None
        if type(offer_id) is not int or offer_id <= 0:
            raise AmbiguousSubmissionError("The Seller API reported success without a valid offer ID.")
        logging.info(f"Published '{offer.title}' as offer {offer_id}.")
        return True


async def main():
    print("--- PlayerAuctions API Publisher ---")
    try:
        credentials = load_credentials(
            ENV_FILE,
            ("PA_USERNAME", "PlayerAuctions username", False),
            ("PA_API_KEY", "PlayerAuctions API key", True),
            ("PA_API_SECRET", "PlayerAuctions API secret", True),
        )

        offers = BATCH.load()
        if not offers:
            return 0
        description = load_description(credentials["PA_USERNAME"])
        if not 100 <= len(description) <= 200_000:
            raise ValueError("The Seller API requires an offer description of 100 to 200,000 characters.")
        for offer in offers:
            if not 8 <= len(offer.title) <= 150:
                raise ValueError(f"The Seller API requires titles of 8 to 150 characters. Review '{offer.title}'.")

        async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=30.0) as client:
            api = SellerAPI(client, credentials["PA_API_KEY"], credentials["PA_API_SECRET"])
            await api.validate_categories(offers)

            async def submit(offer):
                return await api.create_offer(offer, description)

            await BATCH.publish(offers, submit)
    except AmbiguousSubmissionError as exc:
        logging.error(f"{exc} Check '{BATCH.pending_file}' before restarting.")
        return 1
    except (OSError, SubmissionHalt, ValueError) as exc:
        logging.error(str(exc))
        return 1
    return 0


if __name__ == "__main__":
    setup_logging(API_RUNTIME_DIR)
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        logging.error(f"Interrupted. If '{BATCH.pending_file}' exists, check whether that offer was created before restarting.")
        sys.exit(130)
