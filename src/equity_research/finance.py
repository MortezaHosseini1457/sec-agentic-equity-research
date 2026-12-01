"""Normalize consolidated Company Facts and calculate reproducible metrics."""

from dataclasses import dataclass
from datetime import date, timedelta
from math import isfinite

ALIASES = {
    "revenue": ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet", "Revenue"),
    "gross_profit": ("GrossProfit",),
    "operating_income": ("OperatingIncomeLoss", "ProfitLossFromOperatingActivities"),
    "net_income": ("NetIncomeLoss", "ProfitLoss"),
    "eps": ("EarningsPerShareDiluted", "DilutedEarningsLossPerShare"),
    "cash": ("CashAndCashEquivalentsAtCarryingValue", "CashAndCashEquivalents"),
    "assets": ("Assets",),
    "liabilities": ("Liabilities",),
    "equity": ("StockholdersEquity", "EquityAttributableToOwnersOfParent"),
    "current_assets": ("AssetsCurrent", "CurrentAssets"),
    "current_liabilities": ("LiabilitiesCurrent", "CurrentLiabilities"),
    "debt_current": ("LongTermDebtCurrent", "CurrentPortionOfLongtermBorrowings"),
    "debt_noncurrent": ("LongTermDebtNoncurrent", "NoncurrentBorrowings"),
    "operating_cash_flow": ("NetCashProvidedByUsedInOperatingActivities", "CashFlowsFromUsedInOperatingActivities"),
    "capex": ("PaymentsToAcquirePropertyPlantAndEquipment", "PurchaseOfPropertyPlantAndEquipment"),
}
INSTANT = {"cash", "assets", "liabilities", "equity", "current_assets", "current_liabilities",
           "debt_current", "debt_noncurrent"}
FORMS = {"10-K", "10-Q", "20-F", "40-F", "6-K"}


@dataclass(frozen=True)
class Fact:
    metric: str
    value: float
    unit: str
    start: date | None
    end: date
    filed: date
    accession: str
    tag: str
    form: str

    @property
    def period(self):
        if self.start is None:
            return "instant"
        days = (self.end - self.start).days + 1
        if 75 <= days <= 105:
            return "quarter"
        if 350 <= days <= 380:
            return "annual"
        return "other_duration"


@dataclass(frozen=True)
class Metric:
    value: float | None
    sources: tuple[Fact, ...]
    reason: str | None = None


def normalize(payload: dict, cutoff: date) -> list[Fact]:
    """Select the latest eligible observation for each exact metric/unit/period."""
    chosen = {}
    for taxonomy in ("us-gaap", "ifrs-full"):
        concepts = payload.get("facts", {}).get(taxonomy, {})
        for metric, tags in ALIASES.items():
            for priority, tag in enumerate(tags):
                for unit, entries in concepts.get(tag, {}).get("units", {}).items():
                    currency, _, denominator = unit.partition("/")
                    if len(currency) != 3 or not currency.isalpha() or not currency.isupper():
                        continue
                    if denominator != ("shares" if metric == "eps" else ""):
                        continue
                    for row in entries:
                        if not row.get("filed") or not row.get("accn") or row.get("segment"):
                            continue
                        form = row.get("form", "")
                        filed = date.fromisoformat(row["filed"])
                        end = date.fromisoformat(row["end"])
                        start = date.fromisoformat(row["start"]) if row.get("start") else None
                        if (form.removesuffix("/A") not in FORMS or filed > cutoff or end > filed
                                or (start is None) != (metric in INSTANT) or (start and start > end)):
                            continue
                        value = row.get("val")
                        if type(value) not in (int, float) or not isfinite(value):
                            continue
                        fact = Fact(metric, value, unit, start, end, filed, row["accn"], f"{taxonomy}:{tag}", form)
                        key = metric, unit, start, end
                        rank = filed, -priority, row["accn"]
                        if key not in chosen or rank > chosen[key][0]:
                            chosen[key] = rank, fact
    return sorted((entry[1] for entry in chosen.values()), key=lambda f: (f.end, f.metric, f.unit))


def calculate(facts: list[Fact], start: date, end: date, currency: str, *, financial=False):
    """Compute one period using exact matching durations and the closing balance sheet."""
    selected = {
        f.metric: f for f in facts
        if f.end == end and f.start == (None if f.metric in INSTANT else start)
        and f.unit == (f"{currency}/shares" if f.metric == "eps" else currency)
    }
    output = {
        key: Metric(selected[key].value, (selected[key],)) if key in selected
        else Metric(None, (), "No compatible SEC fact for this period and currency.")
        for key in ALIASES
    }

    def derive(key, inputs, formula, *, positive_denominator=False, applicable=True):
        if not applicable:
            output[key] = Metric(None, (), "This ratio is excluded for financial institutions.")
            return
        metrics = [output[name] for name in inputs]
        sources = tuple(dict.fromkeys(fact for metric in metrics for fact in metric.sources))
        values = [metric.value for metric in metrics]
        if None in values:
            output[key] = Metric(None, sources, "One or more required inputs are missing.")
        elif positive_denominator and values[-1] <= 0:
            output[key] = Metric(None, sources, "The denominator must be positive.")
        else:
            output[key] = Metric(formula(*values), sources)

    def ratio(a, b):
        return a / b

    for name in ("gross", "operating", "net"):
        source = {"gross": "gross_profit", "operating": "operating_income", "net": "net_income"}[name]
        derive(f"{name}_margin", (source, "revenue"), ratio, positive_denominator=True)
    derive("current_ratio", ("current_assets", "current_liabilities"), ratio,
           positive_denominator=True, applicable=not financial)
    derive("debt_to_equity", ("debt_current", "debt_noncurrent", "equity"),
           lambda current, noncurrent, equity: (current + noncurrent) / equity,
           positive_denominator=True, applicable=not financial)
    derive("free_cash_flow", ("operating_cash_flow", "capex"), lambda cash, capex: cash - abs(capex),
           applicable=not financial)
    derive("free_cash_flow_margin", ("free_cash_flow", "revenue"), ratio,
           positive_denominator=True, applicable=not financial)
    if 350 <= (end - start).days + 1 <= 380:
        for name, balance in (("return_on_assets", "assets"), ("return_on_equity", "equity")):
            opening = next((fact for fact in facts if fact.metric == balance
                            and fact.unit == currency and fact.end == start - timedelta(days=1)), None)
            inputs = output["net_income"], output[balance]
            sources = tuple(fact for metric in inputs for fact in metric.sources)
            if opening:
                sources += (opening,)
            if not opening or any(metric.value is None for metric in inputs):
                output[name] = Metric(None, sources, "Annual income and opening and closing balances are required.")
            else:
                income, closing = (metric.value for metric in inputs)
                average = (opening.value + closing) / 2
                output[name] = (Metric(income / average, sources) if average > 0 else
                                Metric(None, sources, "The average balance must be positive."))
    return output


def trailing_four_quarters(facts: list[Fact], start: date, end: date, currency: str):
    """Sum current and three adjacent reported quarterly values independently per metric."""
    result = {}
    for name in ("revenue", "net_income", "operating_cash_flow"):
        cursor = end
        quarters = []
        for position in range(4):
            options = [fact for fact in facts if fact.metric == name and fact.unit == currency
                       and fact.period == "quarter" and fact.end == cursor
                       and (position > 0 or fact.start == start)]
            if len(options) != 1:
                break
            quarter = options[0]
            quarters.append(quarter)
            cursor = quarter.start - timedelta(days=1)
        if len(quarters) == 4:
            result[f"ttm_{name}"] = Metric(sum(quarter.value for quarter in quarters), tuple(quarters))
        else:
            result[f"ttm_{name}"] = Metric(None, tuple(quarters), "Four adjacent standalone quarters are required.")
    return result


def growth(current: Fact, previous: Fact) -> Metric:
    """Compare same-kind durations. The caller selects adjacent or prior-year dates."""
    sources = current, previous
    if (current.metric != previous.metric or current.unit != previous.unit
            or current.period != previous.period or current.period not in {"annual", "quarter"}
            or current.start <= previous.end or previous.value <= 0):
        return Metric(None, sources, "Growth requires compatible periods and a positive prior value.")
    return Metric((current.value - previous.value) / previous.value, sources)
