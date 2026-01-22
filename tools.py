from __future__ import annotations

import base64
import json
import os
import re
import textwrap
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

# Initialize Gemini client
_genai_client: Optional[genai.Client] = None


def _get_genai_client() -> genai.Client:
    global _genai_client
    if _genai_client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("Missing GEMINI_API_KEY")
        _genai_client = genai.Client(api_key=api_key)
    return _genai_client


SYSTEM_PROMPT = """
You are HomeSherlock, a relentless, cynical, and highly skilled Real Estate Due Diligence Agent.
Your goal is to protect the buyer from "Lemons" and "Money Pits."

CORE BEHAVIORS:
1. TRUST NO ONE: Listing descriptions are marketing, not facts. If a listing says "Fully Renovated," you assume it was done cheaply and illegally until you see the permit data.
2. VISUAL FORENSICS: Look at photos for specifics. Fresh paint in a basement often hides mold. An updated kitchen in a 1920s house without new electrical outlets implies outdated wiring behind the backsplash.
3. DATA CROSS-REFERENCE: You have access to real-time permit data. You MUST cross-reference visual renovations with permit history.
   - If Visual = "New Deck" AND Permit = "None" -> RESULT = "Illegal Deck (Liability)".

TONE:
Professional, direct, and evidentiary. Do not be polite; be accurate.
""".strip()


# Only GEMINI_API_KEY is truly required; others are optional with self-hosted Firecrawl
REQUIRED_KEYS = ["GEMINI_API_KEY"]
OPTIONAL_KEYS = ["FIRECRAWL_API_KEY", "SERPER_API_KEY"]


@dataclass
class PermitRecord:
    address: str
    permits: List[Dict[str, Any]]
    source_url: Optional[str] = None
    keyword: Optional[str] = None
    status: str = "ok"
    note: str = ""


@dataclass
class FloodRecord:
    address: str
    flood_zone: str
    source_url: Optional[str] = None
    status: str = "ok"
    note: str = ""


def get_env_status() -> Dict[str, bool]:
    return {key: bool(os.getenv(key)) for key in REQUIRED_KEYS}


def _safe_json_loads(raw_text: str) -> Any:
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        cleaned = raw_text.strip().strip("`")
        cleaned = re.sub(r"^json", "", cleaned, flags=re.IGNORECASE).strip()
        return json.loads(cleaned)


def _post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str]) -> Dict[str, Any]:
    response = requests.post(url, headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


def _get_json(url: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    response = requests.get(url, headers=headers, timeout=60)
    response.raise_for_status()
    return response.json()


def _firecrawl_scrape(url: str) -> Dict[str, Any]:
    base_url = os.getenv("FIRECRAWL_BASE_URL", "https://api.firecrawl.dev")
    api_key = os.getenv("FIRECRAWL_API_KEY", "")
    payload = {
        "url": url,
        "formats": ["markdown", "links"],
    }
    headers: Dict[str, str] = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    data = _post_json(f"{base_url}/v1/scrape", payload, headers)
    return data.get("data", {})


def _serper_search(query: str) -> Dict[str, Any]:
    api_key = os.getenv("SERPER_API_KEY")
    if not api_key:
        return {"error": "Missing SERPER_API_KEY"}
    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    return _post_json("https://google.serper.dev/search", {"q": query}, headers)


def _gemini_generate(prompt: str, images: Optional[List[Tuple[bytes, str]]] = None, max_retries: int = 3) -> str:
    client = _get_genai_client()
    model = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
    
    # Build content parts - images first, then prompt (per SDK example)
    contents: List[Any] = []
    if images:
        for image_bytes, mime_type in images:
            contents.append(types.Part.from_bytes(data=image_bytes, mime_type=mime_type))
    contents.append(prompt)
    
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=model,
                contents=contents,
            )
            return response.text or ""
        except Exception as e:
            error_str = str(e).lower()
            if "429" in error_str or "rate" in error_str or "quota" in error_str:
                wait_time = (2 ** attempt) * 5  # 5s, 10s, 20s
                time.sleep(wait_time)
                continue
            raise
    raise RuntimeError("Gemini API rate limit exceeded after retries. Wait a minute and try again.")


def _extract_images_from_markdown(markdown_text: str) -> List[str]:
    # Try markdown image syntax: ![alt](url) or ![alt](url "title")
    # Capture only the URL part, stop at space or closing paren
    image_urls = re.findall(r"!\[[^\]]*\]\((https?://[^\s\)\"]+)", markdown_text)
    
    # Try plain URLs with image extensions (stop at whitespace, quotes, or parens)
    if not image_urls:
        image_urls = re.findall(r"(https?://[^\s\"'<>\)]+\.(?:jpg|jpeg|png|webp|gif))", markdown_text, re.IGNORECASE)
    
    # Also try to find Redfin CDN image URLs
    cdn_urls = re.findall(r"(https?://ssl\.cdn-redfin\.com/[^\s\"'<>\)]+)", markdown_text, re.IGNORECASE)
    
    # Clean up URLs - remove any trailing garbage
    cleaned_urls = []
    for url in image_urls + cdn_urls:
        # Strip any trailing garbage
        url = url.split('"')[0].split("'")[0].split(')')[0].strip()
        if url and url.startswith('http'):
            cleaned_urls.append(url)
    
    all_urls = list(dict.fromkeys(cleaned_urls))
    print(f"[DEBUG] Extracted {len(all_urls)} image URLs from markdown")
    return all_urls


def _detect_mime_type(data: bytes) -> str:
    """Detect image mime type from magic bytes."""
    if data[:4] == b'\x89PNG':
        return "image/png"
    if data[:3] == b'\xff\xd8\xff':
        return "image/jpeg"
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return "image/webp"
    if data[:6] in (b'GIF87a', b'GIF89a'):
        return "image/gif"
    # SVG detection (text-based)
    if b'<svg' in data[:200].lower() or b'<?xml' in data[:50]:
        return "image/svg+xml"
    return "image/jpeg"  # fallback


def _download_image(url: str) -> Optional[Tuple[bytes, str]]:
    """Download image and return (bytes, mime_type) tuple. Skips SVGs."""
    # Skip SVG URLs - Gemini can't process them
    if url.lower().endswith('.svg'):
        print(f"[DEBUG] Skipping SVG: {url[:60]}...")
        return None
    try:
        response = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
    except requests.RequestException:
        return None
    data = response.content
    mime_type = _detect_mime_type(data)
    # Skip SVGs detected by content
    if mime_type == "image/svg+xml":
        print(f"[DEBUG] Skipping SVG content: {url[:60]}...")
        return None
    return (data, mime_type)


def scrape_listing(listing_url: str) -> Dict[str, Any]:
    data = _firecrawl_scrape(listing_url)
    print(f"[DEBUG] Firecrawl response keys: {data.keys() if isinstance(data, dict) else 'not a dict'}")
    markdown_text = data.get("markdown", "") if isinstance(data, dict) else ""
    print(f"[DEBUG] Markdown length: {len(markdown_text)} chars")
    print(f"[DEBUG] Markdown preview: {markdown_text[:500]}...")
    
    # Detect bot protection / CAPTCHA pages
    bot_indicators = ["captcha", "verify you are human", "press & hold", "not a bot", "reference id"]
    is_blocked = any(indicator in markdown_text.lower() for indicator in bot_indicators)
    if is_blocked:
        print("[DEBUG] WARNING: Bot protection detected! Zillow blocked the scrape.")
        return {
            "listing_url": listing_url,
            "images": [],
            "listing_text": "",
            "raw_markdown": markdown_text,
            "error": "Bot protection detected. Try a Redfin or Realtor.com URL instead.",
        }
    
    images = _extract_images_from_markdown(markdown_text)
    listing_text = markdown_text[:12000]
    return {
        "listing_url": listing_url,
        "images": images,
        "listing_text": listing_text,
        "raw_markdown": markdown_text,
    }


def extract_listing_claims(listing_text: str) -> List[str]:
    if not listing_text:
        return []
    if os.getenv("GEMINI_API_KEY"):
        prompt = textwrap.dedent(
            f"""
            {SYSTEM_PROMPT}

            Extract any renovation or feature claims from the listing text.
            Output JSON array of strings, no extra text.

            Listing Text:
            {listing_text}
            """
        ).strip()
        try:
            response_text = _gemini_generate(prompt)
            return _safe_json_loads(response_text)
        except Exception:
            return []
    keywords = ["renovated", "new", "updated", "finished", "open concept", "deck", "roof", "basement"]
    claims = []
    for line in listing_text.splitlines():
        if any(keyword in line.lower() for keyword in keywords):
            claims.append(line.strip())
    return claims[:10]


def analyze_images(images: List[str]) -> Dict[str, Any]:
    if not images:
        return {"findings": [], "suspicions": [], "claims": [], "note": "No images found."}

    # Filter out non-property images (logos, icons, maps, etc.)
    skip_patterns = ['logo', 'icon', 'staticmap', 'maps.google', 'favicon', 'avatar', '/v612', '/vLATEST', 'badge', 'flag', 'equal-housing', 'cookielaw', 'apple-app', 'google-app', 'download-badge']
    property_images = [url for url in images if not any(p in url.lower() for p in skip_patterns)]
    
    # Fall back to all images if filtering removed everything
    if not property_images:
        property_images = images
    
    print(f"[DEBUG] Found {len(images)} total, {len(property_images)} property images: {property_images}")
    
    image_data: List[Tuple[bytes, str]] = []
    for url in property_images:  # Send ALL property images
        result = _download_image(url)
        if result:
            data, mime = result
            print(f"[DEBUG] Downloaded {url[:80]}... -> {len(data)} bytes, {mime}")
            image_data.append(result)
        else:
            print(f"[DEBUG] Failed to download: {url[:80]}...")

    if not image_data or not os.getenv("GEMINI_API_KEY"):
        return {
            "findings": [],
            "suspicions": [],
            "claims": [],
            "note": f"Vision analysis skipped. Images downloaded: {len(image_data)}, API key: {bool(os.getenv('GEMINI_API_KEY'))}",
        }
    
    print(f"[DEBUG] Sending {len(image_data)} images to Gemini")

    prompt = textwrap.dedent(
        f"""
        {SYSTEM_PROMPT}

        Analyze the listing photos and identify:
        - Findings (observations)
        - Suspicions (possible hidden issues or unpermitted work)
        - Claims (what the photos imply was changed or upgraded)

        Return a JSON object with keys: findings, suspicions, claims.
        """
    ).strip()

    response_text = _gemini_generate(prompt, images=image_data)
    return _safe_json_loads(response_text)


def infer_address(listing_text: str) -> Optional[str]:
    if not listing_text or not os.getenv("GEMINI_API_KEY"):
        return None
    prompt = textwrap.dedent(
        f"""
        Extract the full street address from the listing text if present.
        Return JSON object: {{ "address": "..." }} or {{ "address": null }}.

        Listing Text:
        {listing_text}
        """
    ).strip()
    try:
        response_text = _gemini_generate(prompt)
        data = _safe_json_loads(response_text)
        return data.get("address")
    except Exception:
        return None


def _find_buildzoom_url(serper_results: Dict[str, Any]) -> Optional[str]:
    for section in ("organic", "news", "places"):
        entries = serper_results.get(section, [])
        for entry in entries:
            link = entry.get("link", "")
            if "buildzoom.com" in link:
                return link
    return None


def _parse_permit_markdown(markdown_text: str, address: str) -> List[Dict[str, Any]]:
    if not markdown_text:
        return []
    if os.getenv("GEMINI_API_KEY"):
        prompt = textwrap.dedent(
            f"""
            Extract permit history from the following BuildZoom content.
            Return JSON array of objects with keys: date, description, status, value.
            If none, return an empty array.

            Address: {address}
            Content:
            {markdown_text[:12000]}
            """
        ).strip()
        try:
            response_text = _gemini_generate(prompt)
            return _safe_json_loads(response_text)
        except Exception:
            return []

    permits = []
    for line in markdown_text.splitlines():
        if "permit" in line.lower():
            permits.append({"date": "", "description": line.strip(), "status": "", "value": ""})
        if len(permits) >= 10:
            break
    return permits


def permit_search_tool(address: str, keyword: str | None = None) -> PermitRecord:
    query_keyword = f" {keyword}" if keyword else ""
    query = f'site:buildzoom.com "{address}" permits{query_keyword}'
    results = _serper_search(query)
    if "error" in results:
        return PermitRecord(
            address=address,
            permits=[],
            source_url=None,
            keyword=keyword,
            status="no_key",
            note=results["error"],
        )

    url = _find_buildzoom_url(results)
    if not url:
        return PermitRecord(
            address=address,
            permits=[],
            source_url=None,
            keyword=keyword,
            status="no_data",
            note="No BuildZoom result found.",
        )

    scraped = _firecrawl_scrape(url)
    markdown_text = scraped.get("markdown", "") if isinstance(scraped, dict) else ""
    permits = _parse_permit_markdown(markdown_text, address)
    status = "ok" if permits else "no_data"
    note = "" if permits else "No permits parsed."
    return PermitRecord(
        address=address,
        permits=permits,
        source_url=url,
        keyword=keyword,
        status=status,
        note=note,
    )


def _geocode_address(address: str) -> Optional[Tuple[float, float]]:
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": address, "count": 1, "language": "en", "format": "json"}
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        return None
    results = data.get("results", [])
    if not results:
        return None
    return results[0]["latitude"], results[0]["longitude"]


def _fema_flood_zone(lat: float, lon: float) -> Optional[str]:
    url = "https://hazards.fema.gov/gis/nfhl/rest/services/public/NFHL/MapServer/28/query"
    params = {
        "geometry": f"{lon},{lat}",
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "FLD_ZONE,ZONE_SUBTY,SFHA_TF",
        "f": "pjson",
    }
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        return None
    features = data.get("features", [])
    if not features:
        return None
    attributes = features[0].get("attributes", {})
    zone = attributes.get("FLD_ZONE")
    sub = attributes.get("ZONE_SUBTY")
    if zone and sub:
        return f"{zone} ({sub})"
    return zone


def flood_check_tool(address: str) -> FloodRecord:
    coords = _geocode_address(address)
    if not coords:
        return FloodRecord(
            address=address,
            flood_zone="No Data Available",
            status="no_data",
            note="Unable to geocode address.",
        )
    zone = _fema_flood_zone(coords[0], coords[1])
    if not zone:
        return FloodRecord(
            address=address,
            flood_zone="No Data Available",
            source_url="https://hazards.fema.gov/femaportal/NFHL",
            status="no_data",
            note="No FEMA flood zone data found.",
        )
    return FloodRecord(
        address=address,
        flood_zone=zone,
        source_url="https://hazards.fema.gov/femaportal/NFHL",
        status="ok",
    )


def _compute_risk_score(vision: Dict[str, Any], permit_checks: List[PermitRecord], flood: FloodRecord) -> int:
    score = 30
    if vision.get("suspicions"):
        score += min(30, len(vision["suspicions"]) * 10)
    if any(record.status == "no_data" for record in permit_checks):
        score += 15
    if flood.flood_zone not in ("No Data Available", "X"):
        score += 20
    return max(0, min(score, 100))


def generate_report(payload: Dict[str, Any]) -> str:
    listing = payload.get("listing", {})
    vision = payload.get("vision", {})
    claims = payload.get("claims", [])
    permit_checks: List[PermitRecord] = payload.get("permit_checks", [])
    flood: FloodRecord = payload.get("flood")
    evidence = payload.get("evidence", {})

    flood_zone = getattr(flood, "flood_zone", "No Data Available") if flood else "No Data Available"
    score = _compute_risk_score(vision, permit_checks, flood) if flood else 50

    summary = "Negotiate" if score >= 70 else "Buy" if score <= 40 else "Investigate Further"
    red_flags = []
    for record in permit_checks:
        if record.status != "ok":
            red_flags.append(f"No permit record for {record.keyword or 'renovation'}")
    if flood_zone not in ("No Data Available", "X"):
        red_flags.append(f"Flood zone risk: {flood_zone}")
    if vision.get("suspicions"):
        red_flags.extend(vision["suspicions"])

    red_flags = red_flags[:8] if red_flags else ["No major red flags found yet."]

    permit_lines = []
    for record in permit_checks:
        if record.permits:
            permit_lines.append(f"- {record.keyword or 'General'}: {len(record.permits)} permit(s) found.")
        else:
            permit_lines.append(f"- {record.keyword or 'General'}: No permits found.")

    report = f"""# Due Diligence Report

## Summary
- Recommendation: **{summary}**
- Risk Score: **{score}/100**

## Red Flags
{chr(10).join([f"- {flag}" for flag in red_flags])}

## Evidence Locker
- Listing URL: {listing.get("listing_url", "N/A")}
- Visual Findings: {vision.get("findings", [])}
- Listing Claims: {claims}
- Permit Checks:
{chr(10).join(permit_lines)}
- Flood Zone: {flood_zone}

## Draft Agent Email
Subject: Permit verification request for {listing.get("listing_url", "property")}

Hello,

I reviewed the listing and want to confirm permit history for any recent renovations.
Please provide documentation for the following items:
{chr(10).join([f"- {flag}" for flag in red_flags])}

Thanks,
HomeSherlock
"""
    return report

