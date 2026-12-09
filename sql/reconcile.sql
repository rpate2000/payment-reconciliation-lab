-- All amounts are integer minor units. Do not net across currencies.
WITH bank_grouped AS (
  SELECT ref, COUNT(*) AS bank_rows, MIN(posted_date) AS posted_date,
         MIN(amount_minor) AS bank_minor, MIN(currency) AS bank_currency
  FROM bank GROUP BY ref
), refs AS (
  SELECT ref FROM ledger UNION SELECT ref FROM bank
), compared AS (
  SELECT r.ref, COALESCE(l.currency,b.bank_currency) AS currency,
         l.partner, l.value_date, b.posted_date, l.amount_minor AS ledger_minor,
         COALESCE(b.bank_rows,0) AS bank_rows,
         CASE WHEN b.bank_rows=1 THEN b.bank_minor END AS bank_minor,
         CASE WHEN b.bank_rows=1 THEN b.bank_currency END AS bank_currency,
         CASE WHEN l.ref IS NOT NULL THEN
           CAST(julianday(:as_of)-julianday(l.value_date) AS INTEGER) END AS age_days,
         CASE
           WHEN COALESCE(b.bank_rows,0)>1 THEN 'Duplicate bank reference'
           WHEN l.ref IS NULL THEN 'Unmatched bank credit'
           WHEN b.ref IS NULL AND julianday(:as_of)-julianday(l.value_date)<2 THEN 'Pending'
           WHEN b.ref IS NULL THEN 'Missing bank credit'
           WHEN l.currency<>b.bank_currency THEN 'Currency mismatch'
           WHEN l.amount_minor<>b.bank_minor THEN 'Amount mismatch'
           WHEN b.posted_date>date(l.value_date,'+2 days') THEN 'Late settlement'
           ELSE 'Matched'
         END AS status
  FROM refs r LEFT JOIN ledger l ON l.ref=r.ref
              LEFT JOIN bank_grouped b ON b.ref=r.ref
)
SELECT *,
  CASE WHEN status='Missing bank credit' THEN ledger_minor
       WHEN status='Amount mismatch' THEN ledger_minor-bank_minor END AS variance_minor
FROM compared ORDER BY ref;
