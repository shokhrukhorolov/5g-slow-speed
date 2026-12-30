# Predicting slow moments on a 5G network

Can a phone's radio measurements tell us that its download speed will drop below 5 Mbit/s in the next 10 seconds?

**Short answer:** yes, better than just checking whether it is slow right now. A random forest reached an average precision of 0.86, against 0.71 for the simple rule.

![Median download speed by signal strength](images/signal_vs_speed.png)

## What I found
- **A strong signal alone does not mean a fast download.** With all recordings together, the strongest signal even looks slower. The recordings mix 5G with older networks, and parked phones with moving cars.
- **For 5G in a moving car the pattern is clear:** median speed goes from 7.9 Mbit/s at -110 to -100 dBm up to 22.4 Mbit/s above -80 dBm.
- **Recent speed matters a lot.** Signal data alone gives 0.70. Adding the last 5 seconds of speed gives 0.86.

| Model | Average precision | Precision | Recall |
|---|---|---|---|
| Baseline: slow now = slow next | 0.71 | 0.69 | 0.79 |
| Random forest, signal data only | 0.70 | 0.77 | 0.52 |
| Logistic regression, all features | 0.73 | 0.75 | 0.64 |
| Random forest, all features | 0.86 | 0.84 | 0.71 |

## How it works
1. `scripts/combine.py` merges 83 raw files into one CSV
2. `sql/` loads, explores and cleans the data in PostgreSQL
3. `scripts/chart.py` draws the chart
4. `scripts/model.py` trains and tests the models. Each recording is either in train or in test, never in both.

## Ask the data in plain English
`scripts/ask.py` lets you ask a question in normal English. An LLM (Claude) writes the SQL, Python checks that it only reads data, and PostgreSQL runs it in a read-only transaction. If the query fails, the error goes back to the LLM once so it can fix it.

```
pip install anthropic "psycopg[binary]"
export ANTHROPIC_API_KEY=...
python scripts/ask.py "Which recording had the lowest average download speed?"
```

`scripts/eval_ask.py` checks it on 8 questions where I wrote the correct SQL by hand, and prints how many it got right.

## Limits
- Only 21 download recordings from one Irish operator, so results may differ on other networks.
- At the default threshold the model gives fewer false alarms than the baseline, but also misses more slow moments.
- 5 Mbit/s is my own definition of slow.

## Data
[uccmisl/5Gdataset](https://github.com/uccmisl/5Gdataset). D. Raca, D. Leahy, C.J. Sreenan and J.J. Quinlan, *Beyond Throughput, The Next Generation: A 5G Dataset with Channel and Context Metrics*, ACM MMSys 2020. The data is not stored in this repo.