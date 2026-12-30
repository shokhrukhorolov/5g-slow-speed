-- Q1. Rows and traces per app and mobility
SELECT app, mobility, count(*) AS n_rows, count(DISTINCT trace) AS n_traces
FROM measurements_raw
GROUP BY app, mobility
ORDER BY app, mobility;

-- Q2. Share of rows per network type

SELECT networkmode, count(*) AS n_rows,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
FROM measurements_raw
GROUP BY networkmode
ORDER BY n_rows DESC;

-- Q3. Missing values: snr is usable, the ping columns are almost empty
SELECT round(100.0 * count(*) FILTER (WHERE snr IS NULL) / count(*), 1) AS snr_missing_pct,
       round(100.0 * count(*) FILTER (WHERE pingavg IS NULL) / count(*), 1) AS ping_missing_pct
FROM measurements_raw;

-- Q4. Download speed per network type, Mbit/s
-- The mean is far above the median: a few very fast moments pull it up
SELECT networkmode, count(*) AS n_rows,
       round(avg(dl_bitrate) / 1000, 1) AS mean_mbit,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY dl_bitrate) / 1000)::numeric, 1) AS median_mbit
FROM measurements_raw
WHERE app = 'Download'
GROUP BY networkmode
ORDER BY n_rows DESC;