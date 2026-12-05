ALTER TABLE nse_nifty_option_bhavcopy
    ADD COLUMN IF NOT EXISTS trade_time TIME WITH TIME ZONE;

UPDATE nse_nifty_option_bhavcopy
SET trade_time = TIME WITH TIME ZONE '15:40:00+05:30'
WHERE trade_time IS NULL;

ALTER TABLE nse_nifty_option_bhavcopy
    ALTER COLUMN trade_time SET NOT NULL;
