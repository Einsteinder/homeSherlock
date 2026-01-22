from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any, Dict, List
import re

import streamlit as st

from tools import (
    analyze_images,
    extract_listing_claims,
    flood_check_tool,
    generate_report,
    get_env_status,
    infer_address,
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
    env_status = get_env_status()
    missing = [key for key, ok in env_status.items() if not ok]
    if missing:
        append_log(f"Status: Missing keys detected - {', '.join(missing)}.")
    update_phase("phase_1", PhaseStatus.COMPLETED, "Skeleton ready.")
    append_log("Status: Input accepted. Ready for visual inspection.")


def run_phase_2(listing_url: str) -> None:
    update_phase("phase_2", PhaseStatus.IN_PROGRESS, "Scraping listing + vision.")
    append_log("Status: Scraping listing...")
    listing = scrape_listing(listing_url)
    append_log("Status: Gemini Vision detecting renovations...")
    vision = analyze_images(listing.get("images", []))
    claims = extract_listing_claims(listing.get("listing_text", ""))
    st.session_state["data"]["listing"] = listing
    st.session_state["data"]["vision"] = vision
    st.session_state["data"]["claims"] = claims
    update_phase("phase_2", PhaseStatus.COMPLETED, "Visual analysis done.")


def run_phase_3(address: str) -> None:
    update_phase("phase_3", PhaseStatus.IN_PROGRESS, "Querying permits + flood data.")
    if not address:
        inferred = infer_address(st.session_state["data"].get("listing", {}).get("listing_text", ""))
        if inferred:
            address = inferred
            append_log(f"Status: Inferred address - {address}.")
        else:
            append_log("Status: No address inferred. Permit checks may be limited.")
    permits = None
    flood = None
    if address:
        append_log("Status: Checking permit history...")
        permits = permit_search_tool(address=address)
        append_log("Status: Checking flood zone data...")
        flood = flood_check_tool(address=address)
    else:
        append_log("Status: Skipping permit/flood checks (missing address).")
    st.session_state["data"]["permits"] = permits
    st.session_state["data"]["flood"] = flood
    st.session_state["data"]["address"] = address
    update_phase("phase_3", PhaseStatus.COMPLETED, "Permit + flood checks done.")


def run_phase_4() -> None:
    update_phase("phase_4", PhaseStatus.IN_PROGRESS, "Cross-referencing evidence.")
    append_log("Status: Comparing visual evidence vs. legal records...")
    listing = st.session_state["data"].get("listing", {})
    vision = st.session_state["data"].get("vision", {})
    base_permits = st.session_state["data"].get("permits")
    flood = st.session_state["data"].get("flood")
    address = st.session_state["data"].get("address", "")
    claims = st.session_state["data"].get("claims", [])

    keywords = []
    for suspicion in vision.get("suspicions", []):
        keywords.extend(re.findall(r"[A-Za-z]+", suspicion.lower()))
    for claim in claims:
        keywords.extend(re.findall(r"[A-Za-z]+", claim.lower()))
    keyword_candidates = sorted({kw for kw in keywords if len(kw) > 3})
    selected_keywords = keyword_candidates[:3]

    permit_checks = []
    if address:
        for keyword in selected_keywords:
            append_log(f"Status: Suspicious! Checking permits for '{keyword}'...")
            permit_checks.append(permit_search_tool(address=address, keyword=keyword))
    else:
        append_log("Status: Skipping keyword permit checks (missing address).")

    if base_permits:
        permit_checks.append(base_permits)

    st.session_state["data"]["evidence"] = {
        "listing_url": listing.get("listing_url", ""),
        "findings": vision.get("findings", []),
        "suspicions": vision.get("suspicions", []),
        "permits": permit_checks,
        "flood": flood,
    }
    st.session_state["data"]["permit_checks"] = permit_checks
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
        status = phase["status"]
        status_icon = {"completed": "✅", "in_progress": "🔄", "failed": "❌", "not_started": "⏳"}.get(status, "")
        table_rows.append(
            {
                "Phase": phase["name"],
                "Status": f"{status_icon} {status}",
                "Detail": phase["detail"],
            }
        )
    st.table(table_rows)


def render_evidence_section() -> None:
    """Render evidence data in a user-friendly format."""
    data = st.session_state.get("data", {})
    if not data:
        return
    
    st.subheader("📊 Evidence Summary")
    
    # Get listing images
    listing = data.get("listing", {})
    images = listing.get("images", [])[:6]  # Show up to 6 images
    
    # Layout: Images on left, findings on right
    col_images, col_findings = st.columns([1, 1])
    
    with col_images:
        st.markdown("### 📸 Listing Photos")
        if images:
            # Display images in a 2-column grid
            for i in range(0, len(images), 2):
                img_cols = st.columns(2)
                for j, img_col in enumerate(img_cols):
                    if i + j < len(images):
                        with img_col:
                            st.image(images[i + j], use_container_width=True)
        else:
            st.info("No images available.")
    
    with col_findings:
        # Vision findings
        vision = data.get("vision", {})
        
        st.markdown("### 👁️ Visual Findings")
        findings = vision.get("findings", [])
        if findings:
            for finding in findings:
                st.markdown(f"• {finding}")
        else:
            st.info("No visual findings detected.")
        
        st.markdown("### ⚠️ Suspicions")
        suspicions = vision.get("suspicions", [])
        if suspicions:
            for suspicion in suspicions:
                st.warning(suspicion)
        else:
            st.success("No suspicious elements detected.")
    
    # Listing claims
    claims = data.get("claims", [])
    if claims:
        st.markdown("### 📝 Listing Claims")
        for claim in claims:
            st.markdown(f"- {claim}")
    
    # Permit checks
    permits = data.get("permit_checks", [])
    if permits:
        st.markdown("### 🏛️ Permit History")
        for permit in permits:
            if permit and hasattr(permit, 'permits'):
                if permit.permits:
                    for p in permit.permits:
                        st.markdown(f"- **{p.get('type', 'Unknown')}**: {p.get('description', 'N/A')} ({p.get('date', 'N/A')})")
                else:
                    st.info(f"No permits found for: {permit.address}")
            elif permit:
                st.info(f"Permit data: {permit}")
    
    # Flood zone
    flood = data.get("flood")
    if flood:
        st.markdown("### 🌊 Flood Zone")
        zone = flood.flood_zone if hasattr(flood, 'flood_zone') else str(flood)
        if zone in ["X", "C"]:
            st.success(f"Zone {zone} - Low flood risk")
        elif zone in ["A", "AE", "AH", "AO", "V", "VE"]:
            st.error(f"Zone {zone} - HIGH FLOOD RISK ⚠️")
        else:
            st.info(f"Flood Zone: {zone}")
    
    # Address
    address = data.get("address")
    if address:
        st.markdown(f"### 📍 Property Address\n`{address}`")
    
    # Raw data expander
    with st.expander("🔍 View Raw Data (JSON)"):
        st.json(data)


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

    # User-friendly evidence display
    render_evidence_section()


if __name__ == "__main__":
    main()

