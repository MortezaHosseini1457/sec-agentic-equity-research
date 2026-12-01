"""Official SEC submissions, filing documents, and Company Facts."""

import json
import re
import sqlite3
import time
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

FORMS = {"10-K", "10-Q", "8-K", "20-F", "6-K", "40-F"}
_rate_lock = Lock()
_last_request = 0.0


@dataclass(frozen=True)
class Snapshot:
    body: bytes
    retrieved_at: datetime
    stale: bool = False

    def json(self):
        return json.loads(self.body)


@dataclass(frozen=True)
class Company:
    cik: str
    ticker: str
    name: str


@dataclass(frozen=True)
class Filing:
    cik: str
    accession: str
    form: str
    filed: date
    period_end: date | None
    document: str

    @property
    def url(self) -> str:
        root = f"https://www.sec.gov/Archives/edgar/data/{int(self.cik)}"
        return f"{root}/{self.accession.replace('-', '')}/{quote(self.document, safe='')}"


class SecUnavailable(RuntimeError):
    """The SEC request failed and no eligible cached response was available."""


class Edgar:
    def __init__(self, identity: str, data_dir: Path, ttl_hours: float = 6):
        if not re.fullmatch(r".+\s+[^\s@]+@[^\s@]+\.[^\s@]+", identity):
            raise ValueError("Set SEC_IDENTITY to a name followed by a contact email.")
        self.identity = identity
        self.ttl = ttl_hours * 3600
        data_dir.mkdir(parents=True, exist_ok=True)
        self.database = data_dir / "sec.sqlite3"
        self.locks = [Lock() for _ in range(32)]
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS cache (url TEXT PRIMARY KEY, body BLOB, fetched REAL)")

    def connect(self):
        # The context manager also closes the connection on Windows.
        return _transaction(closing(sqlite3.connect(self.database)))

    def _download(self, url: str) -> bytes:
        global _last_request
        request = Request(url, headers={"User-Agent": self.identity, "Accept-Encoding": "identity"})
        for attempt in range(3):
            with _rate_lock:
                time.sleep(max(0, 0.2 - (time.monotonic() - _last_request)))
                _last_request = time.monotonic()
            try:
                with urlopen(request, timeout=20) as response:
                    return response.read()
            except HTTPError as error:
                if error.code not in {429, 500, 502, 503, 504} or attempt == 2:
                    raise SecUnavailable(f"SEC returned HTTP {error.code}.") from None
                retry_after = error.headers.get("Retry-After", "")
                delay = min(60, int(retry_after)) if retry_after.isdigit() else 2 ** attempt
            except (URLError, TimeoutError):
                if attempt == 2:
                    raise SecUnavailable("SEC connection failed.") from None
                delay = 2 ** attempt
            time.sleep(delay)
        raise SecUnavailable("SEC connection failed.")

    def fetch(self, url: str, *, refresh: bool = False, immutable: bool = False) -> Snapshot:
        with self.locks[hash(url) % len(self.locks)]:
            with self.connect() as db:
                row = db.execute("SELECT body, fetched FROM cache WHERE url = ?", (url,)).fetchone()
            if row and not refresh and (immutable or time.time() - row[1] < self.ttl):
                return Snapshot(row[0], datetime.fromtimestamp(row[1], UTC))
            try:
                body = self._download(url)
            except SecUnavailable:
                if row:
                    return Snapshot(row[0], datetime.fromtimestamp(row[1], UTC), stale=True)
                raise
            fetched = time.time()
            with self.connect() as db:
                db.execute("INSERT OR REPLACE INTO cache VALUES (?, ?, ?)", (url, body, fetched))
            return Snapshot(body, datetime.fromtimestamp(fetched, UTC))

    def resolve(self, identifier: str) -> Company:
        query = identifier.strip()
        if re.fullmatch(r"[0-9]{1,10}", query) and int(query):
            cik = query.zfill(10)
            company = self.submissions(cik).json()
            return Company(cik, next(iter(company.get("tickers", [])), ""), company["name"])
        if not query:
            raise ValueError("Enter a company name, ticker or CIK.")
        listing = self.fetch("https://www.sec.gov/files/company_tickers.json").json()
        return resolve_listing(query, listing.values())

    def submissions(self, cik: str, *, refresh: bool = False) -> Snapshot:
        return self.fetch(f"https://data.sec.gov/submissions/CIK{cik}.json", refresh=refresh)

    def company_facts(self, cik: str, *, refresh: bool = False) -> Snapshot:
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        return self.fetch(url, refresh=refresh)

    def filings(self, company: Company, cutoff: date, *, refresh: bool = True):
        snapshot = self.submissions(company.cik, refresh=refresh)
        filing_data = snapshot.json()["filings"]
        groups = [filing_data["recent"]]
        for archive in filing_data.get("files", []):
            if archive["filingFrom"] <= cutoff.isoformat():
                name = quote(archive["name"], safe="")
                payload = self.fetch(f"https://data.sec.gov/submissions/{name}")
                groups.append(payload.json())
        filings = {
            filing.accession: filing
            for group in groups
            for filing in parse_filings(company.cik, group, cutoff)
        }
        return sorted(filings.values(), key=lambda f: (f.filed, f.accession), reverse=True), snapshot


@contextmanager
def _transaction(connection):
    with connection as db, db:
        yield db


def resolve_listing(query: str, listing) -> Company:
    def normalize(value):
        return " ".join(re.findall(r"\w+", value.casefold()))

    ticker, exact, partial = {}, {}, {}
    for entry in listing:
        company = Company(str(entry["cik_str"]).zfill(10), entry["ticker"], entry["title"])
        name = normalize(company.name)
        if company.ticker.casefold() == query.casefold():
            ticker[company.cik] = company
        if normalize(query) == name:
            exact[company.cik] = company
        if normalize(query) and normalize(query) in name:
            partial[company.cik] = company
    matches = ticker or exact or partial
    if len(matches) == 1:
        return next(iter(matches.values()))
    if matches:
        options = ", ".join(sorted(c.ticker for c in matches.values())[:10])
        raise ValueError(f"Ambiguous company name. Use a ticker or CIK. Matches: {options}")
    raise ValueError("Company not found in the SEC ticker mapping. Try its CIK.")


def parse_filings(cik: str, rows: dict, cutoff: date):
    keys = ("accessionNumber", "form", "filingDate", "reportDate", "primaryDocument")
    for accession, form, filed, period, document in zip(*(rows[key] for key in keys), strict=True):
        if form.removesuffix("/A") not in FORMS or not document:
            continue
        published = date.fromisoformat(filed)
        if published <= cutoff:
            yield Filing(cik, accession, form, published, date.fromisoformat(period) if period else None, document)
