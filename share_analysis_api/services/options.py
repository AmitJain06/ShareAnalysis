"""Database queries for NIFTY option expiries and daily chain snapshots."""

from calendar import monthrange
from datetime import date
from decimal import Decimal

from sqlalchemy import distinct, func, select

from share_analysis_api.market_data.models import NiftyOptionBhavcopy
from share_analysis_db import Database


def add_months(value: date, months: int) -> date:
    """Add calendar months, clamping to the last day when necessary."""
    month_index = value.year * 12 + value.month - 1 + months
    year, zero_based_month = divmod(month_index, 12)
    month = zero_based_month + 1
    day = min(value.day, monthrange(year, month)[1])
    return date(year, month, day)


def get_expiries(database: Database, today: date, months_ahead: int = 3) -> list[date]:
    """Return expiry dates present in the database during the requested window."""
    through_date = add_months(today, months_ahead)
    with database.session() as session:
        return list(
            session.scalars(
                select(distinct(NiftyOptionBhavcopy.expiry_date))
                .where(
                    NiftyOptionBhavcopy.expiry_date >= today,
                    NiftyOptionBhavcopy.expiry_date <= through_date,
                )
                .order_by(NiftyOptionBhavcopy.expiry_date)
            )
        )


def get_latest_chain_rows(database: Database, expiry_date: date) -> tuple[date | None, list[NiftyOptionBhavcopy]]:
    """Return every call/put strike from the most recent saved date for an expiry."""
    with database.session() as session:
        latest_date = session.scalar(
            select(func.max(NiftyOptionBhavcopy.trade_date)).where(
                NiftyOptionBhavcopy.expiry_date == expiry_date
            )
        )
        if latest_date is None:
            return None, []
        rows = list(
            session.scalars(
                select(NiftyOptionBhavcopy)
                .where(
                    NiftyOptionBhavcopy.expiry_date == expiry_date,
                    NiftyOptionBhavcopy.trade_date == latest_date,
                )
                .order_by(NiftyOptionBhavcopy.strike_price, NiftyOptionBhavcopy.option_type)
            )
        )
        return latest_date, rows


def group_chain_rows(rows: list[NiftyOptionBhavcopy]) -> list[dict[str, object]]:
    """Group report records into one strike with optional call and put sides."""
    strikes: dict[Decimal, dict[str, object]] = {}
    fields = (
        "instrument_id",
        "trading_symbol",
        "open_price",
        "high_price",
        "low_price",
        "close_price",
        "last_price",
        "previous_close_price",
        "underlying_price",
        "settlement_price",
        "traded_volume",
        "traded_value",
        "trade_count",
        "open_interest",
        "change_in_open_interest",
        "lot_size",
    )
    for row in rows:
        strike = row.strike_price
        if strike is None:
            continue
        entry = strikes.setdefault(strike, {"strike_price": strike, "call": None, "put": None})
        contract = {field: getattr(row, field) for field in fields}
        if row.option_type == "CE":
            entry["call"] = contract
        elif row.option_type == "PE":
            entry["put"] = contract
    return [strikes[strike] for strike in sorted(strikes)]
