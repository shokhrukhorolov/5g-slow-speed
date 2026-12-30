-- One row per trace and second, file downloads only.
-- Streaming apps download in bursts, so a low speed there does not mean a bad network.

DROP TABLE IF EXISTS downloads_clean;

CREATE TABLE downloads_clean AS
SELECT trace,
       mobility,
       to_timestamp(ts, 'YYYY.MM.DD_HH24.MI.SS')::timestamp AS ts,
       bool_or(networkmode = '5G')::int AS is_5g,
       avg(rsrp)  AS rsrp,
       avg(rsrq)  AS rsrq,
       avg(snr)   AS snr,
       avg(cqi)   AS cqi,
       avg(speed) AS phone_speed_kmh,
       avg(dl_bitrate) / 1000.0 AS dl_mbit
FROM measurements_raw
WHERE app = 'Download'
GROUP BY trace, mobility, ts;

-- Does a stronger signal mean a higher speed?
-- All rows together: apparently not
SELECT width_bucket(rsrp, -110, -80, 3) AS signal_band,   -- 0 weakest, 4 strongest
       count(*) AS seconds,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY dl_mbit))::numeric, 1) AS median_mbit
FROM downloads_clean
GROUP BY signal_band
ORDER BY signal_band;

-- Same question, split by mobility and network: on 5G in a moving car, yes
SELECT mobility, is_5g, width_bucket(rsrp, -110, -80, 3) AS signal_band,
       count(*) AS seconds,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY dl_mbit))::numeric, 1) AS median_mbit
FROM downloads_clean
GROUP BY mobility, is_5g, signal_band
ORDER BY mobility, is_5g, signal_band;

\copy (SELECT * FROM downloads_clean ORDER BY trace, ts) TO 'data/downloads_clean.csv' WITH (FORMAT csv, HEADER true)