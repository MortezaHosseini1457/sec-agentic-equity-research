# Financial methodology

Keep SEC observations with filed dates up to the selected date. Deduplicate by metric, unit and exact period boundaries, preferring the latest eligible filing and a configured alias order when filing dates tie. Preserve the accession, filing form, tag and publication date. A later comparative disclosure or amendment can change the selected observation after its publication date.

Duration-based inputs must share exact dates and currency. Balance sheet inputs must match the period end. Reported 75–105-day observations qualify as quarterly and 350–380-day observations qualify as annual. Other durations remain separate from both. This version does not derive standalone quarters from YTD changes.

| Metric | Inputs |
|---|---|
| Gross, operating and net margins | Reported gross profit, operating income or net income divided by positive revenue |
| Current ratio | Current assets divided by positive current liabilities |
| Debt to equity | Reported current plus noncurrent long-term debt divided by positive equity |
| Free cash flow | Operating cash flow minus the absolute reported capex cash outflow |
| Free cash flow margin | Free cash flow divided by positive revenue |

Industrial liquidity and leverage metrics and FCF are withheld for SIC 6000–6799. Missing source inputs and invalid denominators produce null values with reasons. Debt to equity covers the selected long-term debt tags and excludes separate classes of debt where the facts do not supply a consistent total.

Growth uses a positive prior revenue, the same currency and period kind, and a unique candidate near the preceding year or quarter. Annual ROA and ROE divide net income by average opening and closing assets or equity. TTM revenue, net income and operating cash flow sum exactly four adjacent standalone quarters of the same metric and currency.
