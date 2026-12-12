# Payment Reconciliation Lab

A reproducible payments-operations case study: match a payment ledger to bank statement credits, distinguish timing gaps from genuine breaks, and turn the results into an investigation queue. All data is fictional. This is a portfolio simulation, not an employer system or a production settlement tool.

**[Open the interactive dashboard](https://rpate2000.github.io/payment-reconciliation-lab/)** · [Inspect the SQL](sql/reconcile.sql) · [Download the exception data](outputs/exceptions.csv)

## Results at a glance

| Metric | Synthetic snapshot |
|---|---:|
| Ledger payments | 2,400 |
| Bank statement rows | 2,371 |
| On-time exact matches | 2,154 (89.8% of ledger payments) |
| Pending within the SLA | 41 |
| Exceptions to investigate | 217 unique references |

There are 205 ledger-side exceptions and 12 unmatched bank credits. Duplicate bank rows are collapsed for classification, not silently counted as additional payments. The exception queue includes late settlements even when the cash eventually matched. The intentionally elevated exception rate makes the demo easier to explore; it is not a real-world benchmark.

## Live tolerance simulation

Start at 0.00, then compare 24.99 with 25.00. In the full synthetic cohort, 41 amount mismatches become eligible for **manual tolerance review** at 25.00, leaving 176 investigations in the modeled exception queue. The 41 duplicate references remain held. The model uses only on-time, one-to-one same-currency credit rows; it never changes the original classification, exact-match rate, or cash variance. Each currency interprets the threshold in its own units, not through FX conversion.

Currency, bank and reference filters narrow the simulation cohort. Choose **Eligible for tolerance review** or **Remaining modeled exceptions** to inspect the changed queue; the CSV includes both the original status and the modeled classification. The single 25.00 jump is an intentional limitation of the unchanged synthetic seed, not a recommended cutoff.

## View or rebuild

**View:** Open `index.html` in a browser. No server, credentials, or network access required. Filter by exception status, currency, partner or reference; export any filtered view to CSV. The portfolio overview, exception breakdown and quantified shortfall remain fixed to the full baseline dataset. The separate tolerance panel recalculates for the selected currency, partner and reference.

**Rebuild and verify:** Python 3.10+ with its bundled SQLite support; no packages to install.

```sh
python3 build.py
python3 -m unittest -v
node test_dashboard.js
```

Node.js is only needed for the dashboard smoke test. The seeded build regenerates `data/ledger.csv`, `data/bank.csv`, `outputs/exceptions.csv`, and `index.html`. Use the CSV files in Excel, Power BI, or any SQL tool if you want to extend the analysis. The [hosted dashboard](https://rpate2000.github.io/payment-reconciliation-lab/) runs entirely in the browser; no data is uploaded when you filter or export.

## Data and matching rules

- **Ledger:** one expected payment per reference, with expected value date, fictional partner bank, currency code, and amount in integer minor units.
- **Bank:** one row per statement entry, with independent entry ID, payment reference, posting date, currency code and amount. Multiple rows can share a reference.
- **Matching:** pre-aggregate statement rows by reference, take the union of ledger and bank references, then compare. The rule order is duplicate → bank-only → pending or missing → currency mismatch → amount mismatch → late → matched. Only one status is assigned per reference; duplicate cases are held for review before any amount is interpreted.
- **Timing convention:** a credit posted by value date + 2 calendar days meets the demo SLA. At an end-of-day snapshot a credit still missing at age 2 is overdue. At ages 0–1 it is pending. The simulation does not use bank holidays or intraday cutoffs.
- **Variance:** ledger minus bank for comparable currencies; missing aged credits use the full ledger amount. The dashboard sums positive variances per currency only. This is a gross shortfall measure, not a loss estimate. No currency conversions. Ambiguous values are blank, not zero.

## Walk a case like an analyst

Try searching for **PAY-00002**. The bank credit is 25.00 below the expected amount in the same currency. Confirm the reference, currency, and settlement date; then check whether a fee, partial posting, or booking error explains the variance. Record the supporting evidence, assign an owner, and clear the break only after a verified posting or an approved adjustment.

For a second case, search **PAY-00003**. The statement contains two credits for the same reference. Confirm whether one is a duplicate feed row, a genuine second credit, or an approved split settlement before netting anything. The dashboard intentionally withholds a variance in this case.

## Project files

| File | Purpose |
|---|---|
| `sql/reconcile.sql` | SQLite matching logic and exception classification |
| `build.py` | Seeded data generator, SQL runner and dashboard builder |
| `data/` | Generated ledger and statement input CSVs |
| `outputs/exceptions.csv` | Full exception extract with amounts in minor units |
| `index.html` / `dashboard.template.html` | Standalone dashboard / editable source template |
| `test_reconciliation.py` / `test_dashboard.js` | SQL assertions / dashboard behavior smoke test |

Production extensions would include business-calendar SLAs, idempotent feed ingestion, partial-settlement matching, exception ownership and approvals, and an audit log. The demo intentionally excludes those to make the core controls easy to review.

**Interview talking point:** “The first control prevents many-to-many joins from overstating breaks. The second keeps genuine shortfalls separate from payments that are still within SLA. I validated both against a seeded dataset with known outcomes.”
