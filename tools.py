from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class PermitRecord:
    address: str
    permits: List[Dict[str, Any]]
    source_url: Optional[str] = None


@dataclass
class FloodRecord:
    address: str
    flood_zone: str
    source_url: Optional[str] = None


def scrape_listing(listing_url: str) -> Dict[str, Any]:
    """
    Placeholder for Firecrawl-based listing scrape.
    Returns a structured dict with images and listing text.
    """
    return {
        "listing_url": listing_url,
        "images": [],
        "listing_text": "",
    }


def analyze_images(images: List[str]) -> Dict[str, Any]:
    """
    Placeholder for Gemini Vision analysis.
    Returns suspicious findings and claims inferred from visuals.
    """
    return {
        "findings": [],
        "suspicions": [],
        "claims": [],
    }


def permit_search_tool(address: str, keyword: str | None = None) -> PermitRecord:
    """
    Placeholder for Serper + BuildZoom + Firecrawl pipeline.
    Must fail gracefully if no record is found.
    """
    return PermitRecord(address=address, permits=[], source_url=None)


def flood_check_tool(address: str) -> FloodRecord:
    """
    Placeholder for FEMA/Open-Meteo flood zone check.
    """
    return FloodRecord(address=address, flood_zone="No Data Available", source_url=None)


def generate_report(payload: Dict[str, Any]) -> str:
    """
    Placeholder for report generation based on findings.
    """
    return (
        "# Due Diligence Report\n\n"
        "Summary: No data available yet.\n\n"
        "This report will be populated when tools are wired up."
    )

