-- Peripherals database. Facts only: every row needs a source link and the date it was checked.
CREATE TABLE IF NOT EXISTS mice (
    id             INTEGER PRIMARY KEY,
    brand          TEXT NOT NULL,
    model          TEXT NOT NULL,
    weight_g       REAL,
    length_mm      REAL,
    width_mm       REAL,
    height_mm      REAL,
    shape          TEXT,      -- e.g. symmetrical, ergonomic_right
    connection     TEXT NOT NULL CHECK (connection IN ('wired', 'wireless', 'both')),
    sensor         TEXT,
    max_dpi        INTEGER,
    max_polling_hz INTEGER,
    release_year   INTEGER,
    msrp           REAL,      -- manufacturer list price, NOT a live price
    msrp_currency  TEXT,
    notes          TEXT,
    source_url     TEXT NOT NULL CHECK (length(trim(source_url)) > 0),
    verified_on    TEXT NOT NULL CHECK (verified_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    UNIQUE (brand, model)
);

-- Store prices are time-sensitive snapshots; never treat them as manufacturer MSRP.
CREATE TABLE IF NOT EXISTS mouse_offers (
    brand        TEXT NOT NULL,
    model        TEXT NOT NULL,
    retailer     TEXT NOT NULL,
    price_pln    REAL NOT NULL CHECK (price_pln > 0),
    available    INTEGER NOT NULL CHECK (available IN (0, 1)),
    product_url  TEXT NOT NULL CHECK (length(trim(product_url)) > 0),
    checked_on   TEXT NOT NULL CHECK (checked_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    PRIMARY KEY (brand, model, retailer),
    FOREIGN KEY (brand, model) REFERENCES mice (brand, model) ON DELETE CASCADE
);
