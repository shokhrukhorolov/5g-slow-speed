-- Run from the project root:
--   psql -h localhost -p 5432 -U postgres -d telecom -f sql/01_load.sql

DROP TABLE IF EXISTS measurements_raw;

CREATE TABLE measurements_raw (
    app          text,      -- Download, Netflix, Amazon_Prime
    mobility     text,      -- Static, Driving
    trace        text,      -- one recording session (one source file)
    ts           text,      -- like 2020.02.14_13.21.26, you convert it later
    longitude    double precision,
    latitude     double precision,
    speed        integer,   -- phone speed, km/h
    operatorname text,
    cellid       integer,
    networkmode  text,      -- 5G, LTE, HSPA+ ...
    rsrp         numeric,   -- signal strength, dBm (closer to 0 = stronger)
    rsrq         numeric,   -- signal quality, dB
    snr          numeric,   -- signal to noise, dB
    cqi          numeric,   -- channel quality, 0 to 15
    rssi         numeric,
    dl_bitrate   integer,   -- download speed, kbit/s
    ul_bitrate   integer,   -- upload speed, kbit/s
    state        text,
    pingavg numeric, pingmin numeric, pingmax numeric, pingstdev numeric, pingloss numeric,
    cellhex text, nodehex text, lachex text,
    rawcellid    bigint,
    nrxrsrp      numeric,   -- signal of the neighbouring cell
    nrxrsrq      numeric
);

-- the source files write missing values as "-"
\copy measurements_raw FROM 'data/measurements_raw.csv' WITH (FORMAT csv, HEADER true, NULL '-')

SELECT count(*) AS rows_loaded FROM measurements_raw;   -- expect 188711