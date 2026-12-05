"""Database tables for NSE daily NIFTY option reports."""

from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import BigInteger, Date, DateTime, Integer, Numeric, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from share_analysis_db import Base


class NiftyOptionBhavcopy(Base):
    """One complete NSE end-of-day report row for a NIFTY option contract."""

    __tablename__ = "nse_nifty_option_bhavcopy"
    __table_args__ = (
        UniqueConstraint("trade_date", "instrument_id", name="uq_nifty_option_bhavcopy_date_instrument"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trade_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    trade_time: Mapped[time] = mapped_column(Time(timezone=True), nullable=False)
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    actual_expiry_date: Mapped[date | None] = mapped_column(Date)
    option_type: Mapped[str] = mapped_column(String(2), nullable=False, index=True)
    strike_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    open_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    high_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    low_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    close_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    last_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    previous_close_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    underlying_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    settlement_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    traded_value: Mapped[Decimal | None] = mapped_column(Numeric(30, 4))
    instrument_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    open_interest: Mapped[int | None] = mapped_column(BigInteger)
    change_in_open_interest: Mapped[int | None] = mapped_column(BigInteger)
    traded_volume: Mapped[int | None] = mapped_column(BigInteger)
    trade_count: Mapped[int | None] = mapped_column(BigInteger)
    lot_size: Mapped[int | None] = mapped_column(Integer)
    segment: Mapped[str | None] = mapped_column(String(10))
    source: Mapped[str | None] = mapped_column(String(20))
    instrument_type: Mapped[str | None] = mapped_column(String(10))
    isin: Mapped[str | None] = mapped_column(String(20))
    ticker_symbol: Mapped[str | None] = mapped_column(String(30))
    series: Mapped[str | None] = mapped_column(String(10))
    trading_symbol: Mapped[str | None] = mapped_column(String(80))
    session_id: Mapped[str | None] = mapped_column(String(10))
    remarks: Mapped[str | None] = mapped_column(String(100))
    reserved_1: Mapped[str | None] = mapped_column(String(100))
    reserved_2: Mapped[str | None] = mapped_column(String(100))
    reserved_3: Mapped[str | None] = mapped_column(String(100))
    reserved_4: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class NseBhavcopyImport(Base):
    """Idempotency and progress marker for one daily NSE import."""

    __tablename__ = "nse_bhavcopy_imports"

    trade_date: Mapped[date] = mapped_column(Date, primary_key=True)
    instrument_count: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
