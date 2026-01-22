from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any, Dict, List

import streamlit as st

from tools import (
    analyze_images,
    flood_check_tool,
    generate_report,
    permit_search_tool,
    scrape_listing,
)


class PhaseStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class PhaseState:
    phase_id: str
    name: str
    description: str
    status: PhaseStatus = PhaseStatus.NOT_STARTED
    detail: str = ""


PHASES: List[PhaseState] = [
    PhaseState(
        phase_id="phase_1",
        name="Phase 1 (Skeleton)",
        description="Streamlit + Gemini API key + chat interface wiring.",
    ),
    PhaseState(
        phase_id="phase_2",
        name="Phase 2 (Eyes)",
        description="Listing scrape + image analysis.",
    ),
    PhaseState(
        phase_id="phase_3",
        name="Phase 3 (Truth)",
        description="Permit search + flood check.",
    ),
    PhaseState(
        phase_id="phase_4",
        name="Phase 4 (Integration)",
        description="Vision findings trigger permit queries.",
    ),
    PhaseState(
        phase_id="phase_5",
        name="Phase 5 (Polish)",
        description="UI styling + risk flags + report rendering.",
    ),
]


def init_session_state() -> None:
    if "phases" not in st.session_state:
        st.session_state["phases"] = [asdict(phase) for phase in PHASES]
    if "logs" not in st.session_state:
        st.session_state["logs"] = []
    if "data" not in st.session_state:
        st.session_state["data"] = {}
    if "report" not in st.session_state:
        st.session_state["report"] = ""


def append_log(message: str) -> None:
    st.session_state["logs"].append(message)


def update_phase(phase_id: str, status: PhaseStatus, detail: str = "") -> None:
    for phase in st.session_state["phases"]:
        if phase["phase_id"] == phase_id:
            phase["status"] = status.value
            phase["detail"] = detail
            break


def run_phase_1(listing_url: str) -> None:
    update_phase("phase_1", PhaseStatus.IN_PROGRESS, "Initializing app skeleton.")
    append_log("Status: Bootstrapping Streamlit session...")
    if not listing_url:
        raise ValueError("Listing URL is required.")
    update_phase("phase_1", PhaseStatus.COMPLETED, "Skeleton ready.")
    append_log("Status: Input accepted. Ready for visual inspection.")


def run_phase_2(listing_url: str) -> None:
    update_phase("phase_2", PhaseStatus.IN_PROGRESS, "Scraping listing + vision.")
    append_log("Status: Scraping listing...")
    listing = scrape_listing(listing_url)
    append_log("Status: Gemini Vision detecting renovations...")
    vision = analyze_images(listing.get("images", []))
    st.session_state["data"]["listing"] = listing
    st.session_state["data"]["vision"] = vision
    update_phase("phase_2", PhaseStatus.COMPLETED, "Visual analysis done.")


def run_phase_3(address: str) -> None:
    update_phase("phase_3", PhaseStatus.IN_PROGRESS, "Querying permits + flood data.")
    append_log("Status: Checking permit history...")
    permits = permit_search_tool(address=address)
    append_log("Status: Checking flood zone data...")
    flood = flood_check_tool(address=address)
    st.session_state["data"]["permits"] = permits
    st.session_state["data"]["flood"] = flood
    update_phase("phase_3", PhaseStatus.COMPLETED, "Permit + flood checks done.")


def run_phase_4() -> None:
    update_phase("phase_4", PhaseStatus.IN_PROGRESS, "Cross-referencing evidence.")
    append_log("Status: Comparing visual evidence vs. legal records...")
    listing = st.session_state["data"].get("listing", {})
    vision = st.session_state["data"].get("vision", {})
    permits = st.session_state["data"].get("permits")
    flood = st.session_state["data"].get("flood")
    st.session_state["data"]["evidence"] = {
        "listing_url": listing.get("listing_url", ""),
        "findings": vision.get("findings", []),
        "suspicions": vision.get("suspicions", []),
        "permits": permits,
        "flood": flood,
    }
    update_phase("phase_4", PhaseStatus.COMPLETED, "Evidence merged.")


def run_phase_5() -> None:
    update_phase("phase_5", PhaseStatus.IN_PROGRESS, "Generating report output.")
    append_log("Status: Generating due diligence report...")
    report = generate_report(st.session_state["data"])
    st.session_state["report"] = report
    update_phase("phase_5", PhaseStatus.COMPLETED, "Report ready.")


def run_all_phases(listing_url: str, address: str) -> None:
    try:
        run_phase_1(listing_url)
        run_phase_2(listing_url)
        run_phase_3(address)
        run_phase_4()
        run_phase_5()
    except Exception as exc:
        append_log(f"Status: Error - {exc}")
        for phase in st.session_state["phases"]:
            if phase["status"] == PhaseStatus.IN_PROGRESS.value:
                phase["status"] = PhaseStatus.FAILED.value
                phase["detail"] = str(exc)
                break


def reset_state() -> None:
    st.session_state["phases"] = [asdict(phase) for phase in PHASES]
    st.session_state["logs"] = []
    st.session_state["data"] = {}
    st.session_state["report"] = ""


def render_phase_table() -> None:
    table_rows: List[Dict[str, Any]] = []
    for phase in st.session_state["phases"]:
        table_rows.append(
            {
                "Phase": phase["name"],
                "Status": phase["status"],
                "Detail": phase["detail"],
            }
        )
    st.table(table_rows)


def main() -> None:
    st.set_page_config(page_title="HomeSherlock", layout="centered")
    st.title("HomeSherlock - Due Diligence Agent")
    st.caption('Core Philosophy: "Trust, but Verify."')

    init_session_state()

    listing_url = st.text_input("Listing URL", value="")
    address = st.text_input("Property Address", value="")

    col_run, col_reset = st.columns(2)
    with col_run:
        if st.button("Run Investigation"):
            run_all_phases(listing_url=listing_url, address=address)
    with col_reset:
        if st.button("Reset"):
            reset_state()

    st.subheader("Phase States")
    render_phase_table()

    st.subheader("Investigation Log")
    if st.session_state["logs"]:
        st.text("\n".join(st.session_state["logs"]))
    else:
        st.write("No logs yet.")

    if st.session_state["report"]:
        st.subheader("Due Diligence Report")
        st.markdown(st.session_state["report"])


if __name__ == "__main__":
    main()

