"""NIFTY option chain read APIs backed by stored NSE daily snapshots."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from share_analysis_db import Database

from share_analysis_api.services.options import add_months, get_expiries, get_latest_chain_rows, group_chain_rows

INDIA_TZ = ZoneInfo("Asia/Kolkata")
router = APIRouter(prefix="/options", tags=["Options"])


def get_database(request: Request) -> Database:
    """Resolve the process-wide database pool initialized during app startup."""
    database = getattr(request.app.state, "database", None)
    if database is None:
        raise HTTPException(status_code=503, detail="DATABASE_URL is not configured")
    return database


class ExpiryList(BaseModel):
    underlying: str = "NIFTY"
    as_of_date: date
    through_date: date
    expiries: list[date]


class OptionContract(BaseModel):
    instrument_id: int
    trading_symbol: str | None
    open_price: Decimal | None
    high_price: Decimal | None
    low_price: Decimal | None
    close_price: Decimal | None
    last_price: Decimal | None
    previous_close_price: Decimal | None
    underlying_price: Decimal | None
    settlement_price: Decimal | None
    traded_volume: int | None
    traded_value: Decimal | None
    trade_count: int | None
    open_interest: int | None
    change_in_open_interest: int | None
    lot_size: int | None


class OptionStrike(BaseModel):
    strike_price: Decimal
    call: OptionContract | None
    put: OptionContract | None


class OptionChainSnapshot(BaseModel):
    underlying: str = "NIFTY"
    expiry_date: date
    snapshot_date: date
    snapshot_time: time
    data_source: str = "NSE daily F&O bhavcopy"
    strikes: list[OptionStrike]


@router.get("/expiries", response_model=ExpiryList)
def list_expiries(
    database: Annotated[Database, Depends(get_database)],
    months_ahead: Annotated[int, Query(ge=1, le=12)] = 3,
) -> ExpiryList:
    """List stored NIFTY expiries from today through the next three months."""
    today = datetime.now(INDIA_TZ).date()
    through_date = add_months(today, months_ahead)
    return ExpiryList(
        as_of_date=today,
        through_date=through_date,
        expiries=get_expiries(database, today, months_ahead),
    )


@router.get("/chain/{expiry_date}", response_model=OptionChainSnapshot)
def get_option_chain(
    expiry_date: date,
    database: Annotated[Database, Depends(get_database)],
) -> OptionChainSnapshot:
    """Return the latest saved full daily option chain for an expiry."""
    snapshot_date, rows = get_latest_chain_rows(database, expiry_date)
    if snapshot_date is None or not rows:
        raise HTTPException(status_code=404, detail="No saved option chain for this expiry")
    return OptionChainSnapshot(
        expiry_date=expiry_date,
        snapshot_date=snapshot_date,
        snapshot_time=rows[0].trade_time,
        strikes=group_chain_rows(rows),
    )
