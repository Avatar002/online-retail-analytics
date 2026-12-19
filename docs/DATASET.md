# Dataset Documentation

## Source and license

Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository,
DOI [10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), CC BY 4.0.
[Dataset page](https://archive.ics.uci.edu/dataset/502/online+retail+ii).

The unmodified workbook is `data/raw/online_retail_II.xlsx`. Its SHA-256 is recorded in
`data/processed/summary.json`; rerunning the pipeline verifies the same source fingerprint.

## Coverage and structure

The workbook contains two year sheets, `Year 2009-2010` and `Year 2010-2011`, and spans
1 December 2009 through 9 December 2011. The pipeline uses these source fields:

| Source field | Spark name | Type | Meaning |
|---|---|---|---|
| Invoice | `invoice` | string | Invoice identifier; a leading `C` indicates a cancellation |
| StockCode | `stock_code` | string | Product or non-merchandise code |
| Description | `description` | string | Source item description; may be missing |
| Quantity | `quantity` | integer | Units on the invoice line; may be negative |
| InvoiceDate | `invoice_ts` | timestamp | Transaction timestamp |
| Price | `price` | double | Unit price in GBP |
| Customer ID | `customer_id` | integer | Source customer identifier; may be missing |
| Country | `country` | string | Country label from the source |

The machine-readable Spark schema is included in `data/processed/summary.json` after a full
pipeline run.

## Verified processing results

The final Windows/Python 3.12.7 pipeline run read 525,461 and 541,910 rows from the two sheets.
It verified and removed 22,523 identical overlap rows (2010-12-01 08:26 through 2010-12-09
20:01), then removed 11,812 exact duplicates, leaving 1,033,036 rows. The overlap comparison
reported zero asymmetric rows.

After classification, 1,003,214 sale lines total £19,642,692.15 gross sales. The source contains
235,287 missing customer IDs and 4,275 missing descriptions; no values are imputed. The processed
customer table contains 5,852 identified customers. The authoritative, machine-readable results
remain in `data/processed/summary.json`.

## Quality and processing rules

The two sheets overlap for 1–9 December 2010. The overlap is compared in both directions with
`exceptAll`; the older sheet's copy is excluded once after the rows are verified equal. Exact
duplicate lines are then removed. No values are imputed.

The ordered line dispositions are:

1. Cancellation/return: invoice begins with `C` or quantity is negative.
2. Zero/nonpositive: quantity is zero or unit price is not positive.
3. Accounting adjustment: invoice begins with `A`.
4. Non-merchandise: stock code does not begin with five digits.
5. Sale: remaining lines.

Gross merchandise sales use sale lines only and are reported in GBP. Returns are shown separately
and are not netted from the gross figures. Lines without a customer ID remain in sales analysis but
are excluded from RFM and repurchase modeling.

Row counts, missing-value counts, duplicate/overlap reconciliation, line-disposition totals,
identified-sales share and the input fingerprint are computed by Spark and stored in
`data/processed/summary.json`; consult that file for the actual run's values.
