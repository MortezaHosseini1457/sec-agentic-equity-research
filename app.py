"""Streamlit entry point for the SEC research workstation."""

import json
from datetime import date
from uuid import uuid4

import pandas as pd
import plotly.express as px
import streamlit as st
from pydantic import ValidationError

from equity_research.config import Settings
from equity_research.workflow import Research

st.set_page_config(page_title="SEC Equity Research", layout="wide")
st.title("SEC Equity Research")
st.caption("Financial statements and disclosures from SEC EDGAR")


@st.cache_resource
def get_research():
    return Research(Settings.load())


def metric_frame(rows):
    return pd.DataFrame([
        {"Company": row.get("company", ""), "Start": row["start"], "Period end": row["end"],
         "Currency": row["currency"], **row["metrics"]} for row in rows
    ])


def show_report(report, key):
    if report.get("error"):
        st.error(report["error"])
        return
    company = report["company"]
    st.subheader(company["name"])
    st.caption(f"{company['ticker'] or company['cik']} · SEC metadata fetched {report['checked_at']}")
    for warning in report["warnings"]:
        st.warning(warning)
    if metric := report.get("answer_metric"):
        row = report["answer_row"]
        value = row["metrics"].get(metric) if row else None
        name = metric.replace("_", " ").title()
        if value is None:
            st.info(f"{name} is unavailable for the requested period.")
        else:
            percentage = metric.endswith(("_margin", "_yoy", "_qoq"))
            formatted = f"{value:.2%}" if percentage else f"{value:,.2f}"
            unit = "" if percentage or metric in {"current_ratio", "debt_to_equity"} else row["currency"]
            if metric == "eps":
                unit += " per share"
            st.markdown(f"**{name} ? {formatted} {unit}**")
            st.caption(f"Period ended {row['end']}")
            for number, citation in enumerate(row["sources"].get(metric, []), 1):
                if citation["url"]:
                    st.markdown(f"[SEC {number}]({citation['url']}) ? {citation['tag']} ? filed {citation['filed']}")
    rows = report["rows"]
    if rows:
        latest = rows[0]
        st.caption(f"{latest['period'].title()} ended {latest['end']} · {latest['currency']}")
        for column, metric in zip(st.columns(4), ("revenue", "net_income", "operating_margin", "free_cash_flow")):
            value = latest["metrics"][metric]
            formatted = "Unavailable" if value is None else (
                f"{value:.2%}" if metric.endswith("margin") else f"{value:,.0f}"
            )
            column.metric(metric.replace("_", " ").title(), formatted)
        frame = metric_frame(rows).drop(columns="Company")
        st.dataframe(frame, hide_index=True)
        for metric in ("revenue", "operating_margin", "net_income", "free_cash_flow"):
            chart = frame[["Period end", metric]].dropna().sort_values("Period end")
            if len(chart) > 1:
                figure = px.line(chart, x="Period end", y=metric, markers=True,
                                 title=metric.replace("_", " ").title())
                if metric.endswith("margin"):
                    figure.update_yaxes(tickformat=".1%")
                st.plotly_chart(figure, key=f"{key}-{metric}")
        with st.expander("Financial evidence and missing values"):
            for name, sources in latest["sources"].items():
                if latest["missing"].get(name):
                    st.caption(f"{name.replace('_', ' ').title()} · {latest['missing'][name]}")
                for source in sources:
                    label = f"{name} · {source['tag']} · {source['accession']} · filed {source['filed']}"
                    if source["url"]:
                        st.markdown(f"[{label}]({source['url']})")
                    else:
                        st.caption(label)
    if interpretation := report.get("interpretation"):
        st.text(interpretation["text"])
        cited = " ".join(
            f"[SEC {item}]({report['evidence'][item - 1]['source_url']})"
            for item in interpretation["evidence"]
        )
        st.markdown(cited)
    if report["evidence"]:
        st.markdown("#### Filing evidence")
        for item in report["evidence"]:
            label = f"{item['form']} · {item['filed']} · {item['section_title'] or item['accession']}"
            with st.expander(label):
                st.text(item["quote"])
                st.markdown(f"[Open SEC filing]({item['source_url']})")
    if report["filings"]:
        with st.expander("Original SEC filings"):
            for item in report["filings"]:
                st.link_button(f"{item['form']} · filed {item['filed']} · period {item['period_end']}", item["url"])


def markdown_report(reports):
    sections = ["# SEC equity research"]
    for report in reports:
        if report.get("error"):
            sections.append(f"## {report['identifier']}\n\n{report['error']}")
            continue
        sections.append(f"## {report['company']['name']}\n\nSEC metadata fetched {report['checked_at']}.")
        sections.extend(report["warnings"])
        for row in report["rows"][:1]:
            sections.append(f"Period {row['start']} through {row['end']} ({row['currency']}).")
            for name, number in row["metrics"].items():
                if number is not None:
                    links = dict.fromkeys(source["url"] for source in row["sources"][name] if source["url"])
                    citations = " ".join(f"[SEC {index}]({url})" for index, url in enumerate(links, 1))
                    sections.append(f"- {name.replace('_', ' ')}: {number} {citations}".rstrip())
        sections.extend(f"> {item['quote']}\n\n[SEC filing]({item['source_url']})"
                        for item in report["evidence"])
    return "\n\n".join(sections)


def downloads(result, key):
    reports = result["reports"]
    left, middle, right = st.columns(3)
    summary = markdown_report(reports)
    if result.get("warnings"):
        summary += "\n\n## Comparison limitations\n\n" + "\n".join(result["warnings"])
    if result.get("comparative_findings"):
        summary += "\n\n## Comparable findings"
        for finding in result["comparative_findings"]:
            summary += f"\n- {finding['metric']}: highest {finding['highest']}, lowest {finding['lowest']}."
            for number, citation in enumerate(finding["sources"], 1):
                if citation["url"]:
                    summary += f" [SEC {number}]({citation['url']})"
    left.download_button("Download Markdown", summary, "report.md", key=f"{key}-md")
    middle.download_button("Download JSON", json.dumps(result, default=str, indent=2), "report.json",
                           "application/json", key=f"{key}-json")
    if result.get("comparison"):
        right.download_button("Download CSV", metric_frame(result["comparison"]).to_csv(index=False),
                              "comparison.csv", "text/csv", key=f"{key}-csv")


def run(graph, payload, config=None):
    state = None
    with st.status("Running research workflow", expanded=True) as status:
        for state in graph.stream(payload, config=config, stream_mode="values"):
            if state.get("plan"):
                st.write(f"Research route · {state['plan']['path']}")
            if state.get("reports"):
                st.write(f"Company results · {len(state['reports'])}")
        status.update(label="Research workflow finished", state="complete")
    return state


view = st.sidebar.radio("Workspace", ("Overview", "Research Chat", "Company Analysis", "Compare Companies"))
cutoff = st.sidebar.date_input("As of", value=date.today(), max_value=date.today())
period = st.sidebar.selectbox("Reporting period", ("annual", "quarter"))
refresh = st.sidebar.checkbox("Refresh filing documents")
try:
    research = get_research()
except (ValidationError, ValueError):
    st.info("Set SEC_IDENTITY in .env to a name followed by a contact email, then restart Streamlit.")
    st.stop()

payload = {"cutoff": cutoff.isoformat(), "period": period, "manual_refresh": refresh}
if view == "Overview":
    st.write("Explore reported fundamentals, search filing disclosures, and compare companies.")
    identifier = st.text_input("Find a company by ticker, name, or CIK")
    if st.button("Find company") and identifier:
        try:
            company = research.sec.resolve(identifier)
            filings, snapshot = research.sec.filings(company, cutoff)
            st.success(f"{company.name} · CIK {company.cik}")
            st.caption(f"{'Cached' if snapshot.stale else 'Retrieved'} {snapshot.retrieved_at.isoformat()}")
            for filing in filings[:5]:
                st.link_button(f"{filing.form} · {filing.filed}", filing.url)
        except (ValueError, RuntimeError) as error:
            st.error(str(error))
    if st.session_state.get("activity"):
        st.subheader("Recent research")
        st.write(st.session_state.activity[-5:])
elif view == "Research Chat":
    company = st.text_input("Company override", placeholder="Ticker, name or CIK")
    if st.button("Reset conversation") or "thread" not in st.session_state:
        if "thread" in st.session_state:
            research.chat.checkpointer.delete_thread(st.session_state.thread)
        st.session_state.thread = str(uuid4())
        st.session_state.messages = []
    for index, (question, report) in enumerate(st.session_state.messages):
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            show_report(report, f"history-{index}")
    st.caption("Try asking for quarterly revenue or risk factors from the latest annual filing.")
    if question := st.chat_input("Ask about an SEC-reporting company"):
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            result = run(research.chat, {**payload, "question": question, "company": company},
                         {"configurable": {"thread_id": st.session_state.thread}})
            report = result["reports"][-1]
            show_report(report, "current")
            st.session_state.messages.append((question, report))
            st.session_state.setdefault("activity", []).append(question)
elif view == "Company Analysis":
    company = st.text_input("Company", placeholder="Ticker, name or CIK")
    if st.button("Generate company report", type="primary") and company.strip():
        with st.spinner("Refreshing SEC data and retrieving filing evidence…"):
            report = research.company_report(
                company, cutoff, period, "both",
                "Business segments, management discussion, material risks and recent disclosures", refresh,
            )
        st.session_state.company_report = report
        st.session_state.setdefault("activity", []).append(company)
    if report := st.session_state.get("company_report"):
        show_report(report, "company")
        downloads({"reports": [report]}, "company")
else:
    companies = st.text_input("Companies (comma-separated)", placeholder="AAPL, MSFT")
    if st.button("Compare companies", type="primary"):
        ids = list(dict.fromkeys(value.strip() for value in companies.split(",") if value.strip()))
        if 2 <= len(ids) <= 8:
            st.session_state.comparison = run(
                research.compare, {**payload, "companies": ids},
                {"max_concurrency": research.settings.max_concurrent_companies},
            )
            st.session_state.setdefault("activity", []).append(companies)
        else:
            st.error("Enter two to eight distinct company identifiers.")
    if result := st.session_state.get("comparison"):
        for warning in result["warnings"]:
            st.warning(warning)
        rows = result["comparison"]
        if rows:
            frame = metric_frame(rows)
            st.dataframe(frame, hide_index=True)
            if len(rows) >= 2 and not result["warnings"]:
                for metric in ("revenue", "operating_margin", "free_cash_flow"):
                    valid = frame.dropna(subset=[metric])
                    if not valid.empty:
                        chart = px.bar(valid, x="Company", y=metric, color="Company")
                        if metric.endswith("margin"):
                            chart.update_yaxes(tickformat=".1%")
                        st.plotly_chart(chart)
        if result.get("comparative_findings"):
            st.subheader("Comparable findings")
            for finding in result["comparative_findings"]:
                label = finding["metric"].replace("_", " ").title()
                citations = " ".join(
                    f"[SEC {number}]({source['url']})"
                    for number, source in enumerate(finding["sources"], 1) if source["url"]
                )
                st.markdown(f"**{label}** ? Highest {finding['highest']}, lowest {finding['lowest']}. {citations}")
        for index, report in enumerate(result["reports"]):
            show_report(report, f"compare-{index}")
        downloads(result, "comparison")
