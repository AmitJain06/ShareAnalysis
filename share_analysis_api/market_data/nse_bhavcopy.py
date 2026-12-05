"""Download and persist NIFTY option rows from NSE's daily FO bhavcopy."""

from __future__ import annotations

import argparse
import csv
import io
import logging
import time
import urllib.error
import urllib.request
import zipfile
from datetime import date, datetime, time as datetime_time, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.dialects.postgresql import insert

from share_analysis_db import Base, Database
from share_analysis_api.market_data.models import NiftyOptionBhavcopy, NseBhavcopyImport

logger = logging.getLogger("nse_bhavcopy")
NIFTY_SYMBOL = "NIFTY"
INDIA_TZ = ZoneInfo("Asia/Kolkata")
HISTORICAL_EOD_TIME = datetime_time(15, 40, tzinfo=timezone(timedelta(hours=5, minutes=30)))
ARCHIVE_URL = (
    "https://nsearchives.nseindia.com/content/fo/"
    "BhavCopy_NSE_FO_0_0_0_{date}_F_0000.csv.zip"
)
USER_AGENT = "Mozilla/5.0 (compatible; ShareAnalysisDataImporter/1.0)"
NUMERIC_FIELDS = {
    "StrkPric": "strike_price",
    "OpnPric": "open_price",
    "HghPric": "high_price",
    "LwPric": "low_price",
    "ClsPric": "close_price",
    "LastPric": "last_price",
    "PrvsClsgPric": "previous_close_price",
    "UndrlygPric": "underlying_price",
    "SttlmPric": "settlement_price",
    "TtlTrfVal": "traded_value",
}
INTEGER_FIELDS = {
    "FinInstrmId": "instrument_id",
    "OpnIntrst": "open_interest",
    "ChngInOpnIntrst": "change_in_open_interest",
    "TtlTradgVol": "traded_volume",
    "TtlNbOfTxsExctd": "trade_count",
    "NewBrdLotQty": "lot_size",
}
TEXT_FIELDS = {
    "Sgmt": "segment",
    "Src": "source",
    "FinInstrmTp": "instrument_type",
    "ISIN": "isin",
    "TckrSymb": "ticker_symbol",
    "SctySrs": "series",
    "FinInstrmNm": "trading_symbol",
    "SsnId": "session_id",
    "Rmks": "remarks",
    "Rsvd1": "reserved_1",
    "Rsvd2": "reserved_2",
    "Rsvd3": "reserved_3",
    "Rsvd4": "reserved_4",
}
UPSERT_FIELDS = [*NUMERIC_FIELDS.values(), *INTEGER_FIELDS.values(), *TEXT_FIELDS.values()]


class InvalidBhavcopyError(ValueError):
    """The NSE response was not a valid FO UDiFF bhavcopy."""


def _decimal(value: str | None, field: str) -> Decimal | None:
    if value is None or not value.strip():
        return None
    try:
        return Decimal(value.strip())
    except InvalidOperation as exc:
        raise InvalidBhavcopyError(f"Invalid numeric value in {field}") from exc


def _integer(value: str | None, field: str) -> int | None:
    if value is None or not value.strip():
        return None
    try:
        return int(value.strip())
    except ValueError as exc:
        raise InvalidBhavcopyError(f"Invalid integer value in {field}") from exc


def parse_bhavcopy(content: bytes, expected_date: date) -> list[dict[str, Any]]:
    """Parse one official UDiFF FO archive, retaining all NIFTY CE/PE rows."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            csv_names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
            if len(csv_names) != 1:
                raise InvalidBhavcopyError("Expected one CSV in the NSE archive")
            raw = archive.read(csv_names[0])
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="strict")))
        required = {"TradDt", "BizDt", "FinInstrmId", "TckrSymb", "XpryDt", "StrkPric", "OptnTp"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise InvalidBhavcopyError("NSE CSV does not have the expected UDiFF columns")
        result: list[dict[str, Any]] = []
        pulled_at = datetime.now(INDIA_TZ)
        trade_time = pulled_at.timetz() if expected_date >= pulled_at.date() else HISTORICAL_EOD_TIME
        for row in reader:
            if row.get("TckrSymb", "").strip() != NIFTY_SYMBOL:
                continue
            option_type = row.get("OptnTp", "").strip()
            if option_type not in {"CE", "PE"}:
                continue
            trade_date = date.fromisoformat(row["TradDt"].strip())
            if trade_date != expected_date:
                raise InvalidBhavcopyError("NSE report date does not match the requested date")
            item: dict[str, Any] = {
                "trade_date": trade_date,
                "trade_time": trade_time,
                "business_date": date.fromisoformat(row["BizDt"].strip()),
                "expiry_date": date.fromisoformat(row["XpryDt"].strip()),
                "actual_expiry_date": date.fromisoformat(row["FininstrmActlXpryDt"].strip())
                if row.get("FininstrmActlXpryDt", "").strip()
                else None,
                "option_type": option_type,
            }
            for source, target in NUMERIC_FIELDS.items():
                item[target] = _decimal(row.get(source), source)
            for source, target in INTEGER_FIELDS.items():
                item[target] = _integer(row.get(source), source)
            for source, target in TEXT_FIELDS.items():
                item[target] = row.get(source, "").strip() or None
            item["created_at"] = pulled_at
            result.append(item)
        return result
    except (zipfile.BadZipFile, UnicodeDecodeError, KeyError, csv.Error) as exc:
        raise InvalidBhavcopyError("Could not read the NSE UDiFF archive") from exc


def download_bhavcopy(trade_date: date, *, timeout: float = 30) -> bytes | None:
    """Fetch a day's ZIP; return None when NSE has no file for that date."""
    url = ARCHIVE_URL.format(date=trade_date.strftime("%Y%m%d"))
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/zip,*/*"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status != 200:
                raise RuntimeError(f"NSE returned HTTP {response.status}")
            return response.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise RuntimeError(f"NSE download failed with HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("Could not reach NSE archive") from exc


def _persist_day(database: Database, trade_date: date, rows: list[dict[str, Any]]) -> None:
    with database.transaction() as session:
        for start in range(0, len(rows), 500):
            statement = insert(NiftyOptionBhavcopy).values(rows[start : start + 500])
            update_values = {field: getattr(statement.excluded, field) for field in UPSERT_FIELDS}
            update_values.update(
                {
                    "business_date": statement.excluded.business_date,
                    "trade_time": statement.excluded.trade_time,
                }
            )
            statement = statement.on_conflict_do_update(
                index_elements=["trade_date", "instrument_id"],
                set_=update_values,
            )
            session.execute(statement)
        statement = insert(NseBhavcopyImport).values(
            trade_date=trade_date,
            instrument_count=len(rows),
            status="loaded" if rows else "no_nifty_options",
            imported_at=datetime.now().astimezone(),
        )
        statement = statement.on_conflict_do_update(
            index_elements=["trade_date"],
            set_={
                "instrument_count": statement.excluded.instrument_count,
                "status": statement.excluded.status,
                "imported_at": statement.excluded.imported_at,
            },
        )
        session.execute(statement)


def import_date_range(
    database: Database,
    start_date: date,
    end_date: date,
    *,
    request_delay: float = 0.25,
    skip_imported: bool = False,
) -> dict[str, int]:
    """Download each calendar day's report and upsert NIFTY option rows."""
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date")
    Base.metadata.create_all(database.engine, tables=[NiftyOptionBhavcopy.__table__, NseBhavcopyImport.__table__])
    counters = {"dates": 0, "loaded_dates": 0, "missing_reports": 0, "rows": 0, "skipped": 0}
    day = start_date
    while day <= end_date:
        counters["dates"] += 1
        if skip_imported:
            with database.session() as session:
                previous = session.get(NseBhavcopyImport, day)
            if previous and previous.status in {"loaded", "no_nifty_options"}:
                counters["skipped"] += 1
                day += timedelta(days=1)
                continue
        try:
            archive = download_bhavcopy(day)
            if archive is None:
                counters["missing_reports"] += 1
                logger.info("No NSE bhavcopy published for %s", day)
            else:
                rows = parse_bhavcopy(archive, day)
                _persist_day(database, day, rows)
                counters["loaded_dates"] += 1
                counters["rows"] += len(rows)
                logger.info("Saved %s NIFTY option rows for %s", len(rows), day)
        except Exception:
            logger.exception("Import failed for %s; earlier dates remain committed", day)
            raise
        day += timedelta(days=1)
        if request_delay > 0 and day <= end_date:
            time.sleep(request_delay)
    return counters


def main() -> None:
    parser = argparse.ArgumentParser(description="Import NSE daily NIFTY options bhavcopy to PostgreSQL")
    parser.add_argument("--from-date", type=date.fromisoformat, required=True, help="First date (YYYY-MM-DD)")
    parser.add_argument("--to-date", type=date.fromisoformat, required=True, help="Last date (YYYY-MM-DD)")
    parser.add_argument("--delay", type=float, default=0.25, help="Seconds between NSE requests")
    parser.add_argument("--skip-imported", action="store_true", help="Skip dates already recorded as imported")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    database = Database.from_env()
    try:
        summary = import_date_range(
            database,
            args.from_date,
            args.to_date,
            request_delay=args.delay,
            skip_imported=args.skip_imported,
        )
        logger.info("Import complete: %s", summary)
    finally:
        database.dispose()


if __name__ == "__main__":
    main()
