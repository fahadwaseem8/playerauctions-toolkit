import asyncio
import csv
import logging
import math
import random
import sys
from codecs import BOM_UTF8
from dataclasses import dataclass
from getpass import getpass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Tuple
from urllib.parse import quote

from dotenv import dotenv_values, set_key


ROOT_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1]
)
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", ROOT_DIR))
ENV_FILE = ROOT_DIR / ".env"
OFFERS_FILE = ROOT_DIR / "data" / "offers.csv"
DESCRIPTION_FILE = RESOURCE_DIR / "assets" / "offers.description.html"
OFFER_COLUMNS = ("title", "price", "category")
REQUEST_DEADLINE_SECONDS = 60
GAME_ID = 7464
OFFER_DURATION_DAYS = 30
TOTAL_UNIT = 100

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


@dataclass(frozen=True)
class Offer:
    title: str
    price: float
    category_id: int
    source_row: Tuple[str, str, str]


class AmbiguousSubmissionError(Exception):
    """The write may have reached the server, but its result is unknown."""


class SubmissionHalt(Exception):
    """A definitive response requires stopping the batch."""


def read_env(path=ENV_FILE):
    return dotenv_values(path, interpolate=False, encoding="utf-8-sig")


def save_env(path, **values):
    path.touch(mode=0o600, exist_ok=True)
    with path.open("rb") as file:
        encoding = "utf-8-sig" if file.read(len(BOM_UTF8)) == BOM_UTF8 else "utf-8"
    for key, value in values.items():
        set_key(path, key, value, encoding=encoding)


def load_credentials(path, *fields):
    settings = read_env(path)
    credentials = {}
    new_values = {}
    for key, label, hidden in fields:
        value = (settings.get(key) or "").strip()
        if not value:
            prompt = getpass if hidden else input
            try:
                value = prompt(f"Enter your {label}: ").strip()
            except EOFError as exc:
                raise ValueError(f"Set {key} in '{path}' or enter it at the prompt.") from exc
            if not value:
                raise ValueError(f"{label} cannot be empty.")
            new_values[key] = value
        credentials[key] = value

    if new_values:
        save_env(path, **new_values)
    return credentials


def load_description(username):
    return DESCRIPTION_FILE.read_text(encoding="utf-8").replace(
        "{STORE_URL_PLACEHOLDER}",
        f"https://www.playerauctions.com/store/{quote(username, safe='')}/",
    )


def setup_logging(runtime_dir):
    runtime_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(runtime_dir / "publisher.log", encoding="utf-8"), logging.StreamHandler()],
    )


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
    if not math.isfinite(price) or price < 5.00:
        raise ValueError(f"{location}: Price is ${price:.2f}. PlayerAuctions requires a minimum of $5.00.")

    if category_str not in CATEGORY_IDS:
        raise ValueError(f"{location}: Unknown category '{category_str}'. Valid categories: {', '.join(CATEGORY_IDS)}.")

    return Offer(title, price, CATEGORY_IDS[category_str], row)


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


class OfferBatch:
    def __init__(self, runtime_dir, source_file=OFFERS_FILE):
        self.source_file = source_file
        self.queue_file = runtime_dir / "offers_remaining.csv"
        self.pending_file = runtime_dir / "pending_submission.csv"

    def load(self):
        migrate_legacy_state(self.pending_file)
        migrate_legacy_state(self.queue_file)
        if self.pending_file.exists():
            raise ValueError(
                f"An earlier submission has an unknown outcome. See '{self.pending_file}'. "
                f"If the offer was created and its row is still in '{self.queue_file}', remove one matching row. "
                "Delete the pending file after resolving the outcome, then rerun."
            )

        if self.queue_file.exists():
            offers = self._read_offers(self.queue_file)
            if offers:
                logging.info(f"Resuming with {len(offers)} remaining offers from '{self.queue_file}'.")
                return offers

        legacy_path = self.source_file.with_suffix(".txt")
        if not self.source_file.exists() and legacy_path.exists():
            offers = [
                parse_offer_row(row, line_number, legacy_path)
                for line_number, row in read_legacy_offer_rows(legacy_path)
            ]
            write_offer_rows(self.source_file, (offer.source_row for offer in offers))
            logging.info(f"Converted '{legacy_path}' to '{self.source_file}'.")
        else:
            offers = self._read_offers(self.source_file)

        if offers:
            random.shuffle(offers)
            write_offer_rows(self.queue_file, (offer.source_row for offer in offers))
            logging.info(f"Queued {len(offers)} offers from '{self.source_file}' in randomized order.")
        else:
            logging.info(f"No offers found in '{self.source_file}'.")
        return offers

    @staticmethod
    def _read_offers(path):
        return [parse_offer_row(row, line_number, path) for line_number, row in read_offer_rows(path)]

    def _remove_offer(self, source_row):
        remaining = [row for _, row in read_offer_rows(self.queue_file)]
        remaining.remove(source_row)
        write_offer_rows(self.queue_file, remaining)

    async def publish(self, offers, submit):
        rejected = 0
        logging.info(f"Starting submission pass for {len(offers)} offers.")
        for index, offer in enumerate(offers, 1):
            # Exclusive creation prevents an in-flight marker from being overwritten.
            with self.pending_file.open("x", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(OFFER_COLUMNS)
                writer.writerow(offer.source_row)
            try:
                success = await submit(offer)
            except SubmissionHalt:
                self.pending_file.unlink()
                raise

            if success:
                try:
                    self._remove_offer(offer.source_row)
                except (OSError, ValueError) as exc:
                    raise AmbiguousSubmissionError(f"Could not save progress to '{self.queue_file}': {exc}") from exc
            else:
                rejected += 1
            self.pending_file.unlink()

            if index < len(offers):
                logging.info(f"Waiting five seconds before the next offer ({index}/{len(offers)} attempted).")
                await asyncio.sleep(5)

        if rejected:
            logging.warning(f"{rejected} rejected offer(s) are still queued in '{self.queue_file}'.")
        else:
            logging.info("Bulk submission completed successfully.")
