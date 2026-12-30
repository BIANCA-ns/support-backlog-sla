# Does the method hold up on real data? NYC 311

This companion section uses **real public data** and is kept apart from the synthetic Punchwell data. It tests one choice from the main project: open tickets must be included when estimating how long work takes.

![Estimate against outcome](../images/nyc311_check.png)

## The test

Take every 311 request created in September 2026 for two New York City agencies: DOT (streets and signals) and DPR (parks and trees). Pretend it is September 30, when many requests are still open. Estimate the share closed within N days in two ways. Then compare both with what really happened, using the closings recorded by December.

| Closed within 14 days | From closed requests only | With open requests included | What happened |
|---|---|---|---|
| DOT | 96.1% | 79.0% | 79.6% |
| DPR | 94.4% | 39.2% | 39.2% |

- **Including open requests was accurate:** within 1.1 percentage points of the outcome at 3, 7, 14 and 21 days.
- **Using closed requests only was far too optimistic.** For DPR it showed a median of 1.0 day. The real median was 44 days.

## Backlog

The same equation (opening + received - closed) matches the number of open requests counted directly by the data portal. DPR matches exactly in all six months. DOT is off by at most 5 requests a month, because a few records have a closing date earlier than their creation date.

DPR's recorded open requests grew from 114,007 to 120,035 in September. This is what the public records show. Some old requests may be finished but never closed in the system, so it is not a measure of the agency's real workload.

## Source

- **Dataset:** [311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/d/erm2-nwe9), NYC Open Data, ID `erm2-nwe9`
- **Accessed:** December 22, 2026. The portal is updated daily, so a new download will differ slightly.
- **Extract:** 40,275 requests and 7 columns. No addresses, coordinates or free text were downloaded. 13 requests with impossible closing dates are left out of the time estimates.

Time is in calendar days because the agencies' working hours and service targets are not in the data. These results say nothing about whether either agency met its targets.

## Run it

```bash
python nyc311/fetch_311.py   # optional: downloads a fresh extract
python nyc311/run_311.py
python nyc311/plot_311.py
```
