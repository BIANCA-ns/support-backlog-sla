# Method memo: business hours, SLA and backlog rules

## The business-hours clock

Support is open **Monday to Friday, 8 AM to 8 PM US Eastern**, except on the company holidays in `data/raw/holidays.csv`. The SLA clock runs only during those 12 hours.

- **First response:** 4 business hours from creation.
- **Resolution:** 24 business hours from creation, which is two full support days.
- Tickets created while the desk is closed start counting at the next opening.
- The clock does not pause while waiting for the customer, because the export has no such status.

**Example.** A ticket created on Friday, September 4 at 6 PM and answered on Tuesday, September 8 at 9 AM used **3 business hours**: two on Friday evening and one on Tuesday. Monday was Labor Day. The wall clock says 87 hours. The ticket met the target.

**Why business hours?** The desk is closed on nights and weekends, so a wall clock would mark the team late for hours it was never staffed. The choice matters: on calendar hours, the September results would be 62.7% for first response and 51.3% for resolution, instead of 75% and 65%.

## Which tickets count

| Rule | On time / eligible | Rate |
|---|---|---|
| **All tickets received (headline)** | 780 / 1,200 | **65.0%** |
| Mature tickets: resolved, or open more than 24 business hours | 780 / 1,144 | 68.2% |
| Resolved tickets only | 780 / 944 | 82.6% |
| First resolution instead of final | 785 / 1,200 | 65.4% |
| Calendar hours | 616 / 1,200 | 51.3% |

The headline counts every ticket received, as in the case brief. It is slightly strict: 56 tickets were still open but had not yet used their 24 hours. The "mature" rule leaves those out.

**Resolved only is misleading.** It drops the 256 September tickets that were still open, which are often the hardest ones. It is like rating a restaurant's speed by asking only the people who already got their food.

For the same reason, the median time to resolve is **8.5 business hours** when open tickets are included (Kaplan-Meier method) and 4.1 when they are dropped. The 90th percentile is 52.1 hours for resolved tickets. With open tickets included it is not reached, because more than 10% of tickets have no resolution yet.

## Backlog and reopened tickets

Closing backlog = opening backlog + received - resolved: 180 + 1,200 - 1,080 = **300**.

A ticket counts as resolved once, at its **final** resolution. A ticket solved and then reopened stays in the backlog until it is solved for good.

The event log gives a second route that counts every solve and reopen when it happened: 176 + 1,200 + 38 reopened - 1,114 solves = **300**. The opening number is four lower because four tickets looked solved on September 1 and were reopened later.

## Priority changes

Results use the final priority. The initial priority is kept, and both versions are in `data/processed/segments.csv`. The largest difference in on-time rate between them is 1.4 percentage points.

## Capacity estimate

| Step | Calculation | Result |
|---|---|---|
| Monthly gap | 340 received - 238 resolved | 102 tickets |
| Hours to close the gap | 102 / 0.513 tickets per hour | 199 hours |
| Agents to stop growth | 199 / 154.5 hours per agent | 1.3 |
| Agents to clear the excess | (212 - 44) / 3 months, same productivity | 0.7 |

The 44 is the team's median month-end backlog from April to June, before it started to climb.
