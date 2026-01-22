"""
HomeSherlock FastAPI Backend
"""
from __future__ import annotations

import sys
import os

# Add parent directory to path for tools import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional
import asyncio

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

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


# Pydantic models for API
class InvestigationRequest(BaseModel):
    listing_url: str
    address: Optional[str] = None


class InvestigationStatus(BaseModel):
    phase: str
    status: str
    message: str


class InvestigationResult(BaseModel):
    success: bool
    listing: Optional[Dict[str, Any]] = None
    vision: Optional[Dict[str, Any]] = None
    claims: Optional[List[str]] = None
    permits: Optional[List[Any]] = None
    flood: Optional[Dict[str, Any]] = None
    address: Optional[str] = None
    report: Optional[str] = None
    error: Optional[str] = None
    phases: List[Dict[str, str]] = []


# In-memory store for investigation progress
investigations: Dict[str, InvestigationResult] = {}
investigation_logs: Dict[str, List[str]] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("HomeSherlock API starting...")
    yield
    # Shutdown
    print("HomeSherlock API shutting down...")


app = FastAPI(
    title="HomeSherlock API",
    description="AI-powered real estate due diligence",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def add_log(investigation_id: str, message: str):
    if investigation_id not in investigation_logs:
        investigation_logs[investigation_id] = []
    investigation_logs[investigation_id].append(message)
    print(f"[{investigation_id}] {message}")


def run_investigation(investigation_id: str, listing_url: str, address: Optional[str]):
    """Run the full investigation pipeline."""
    result = InvestigationResult(success=False, phases=[])
    
    try:
        # Phase 1: Setup
        add_log(investigation_id, "Phase 1: Initializing...")
        result.phases.append({"phase": "Setup", "status": "completed"})
        
        # Phase 2: Scrape listing
        add_log(investigation_id, "Phase 2: Scraping listing...")
        listing = scrape_listing(listing_url)
        result.listing = listing
        
        if listing.get("error"):
            add_log(investigation_id, f"Warning: {listing.get('error')}")
        
        result.phases.append({"phase": "Scrape", "status": "completed"})
        
        # Phase 3: Vision analysis
        add_log(investigation_id, "Phase 3: Analyzing images with AI...")
        images = listing.get("images", [])
        vision = analyze_images(images)
        result.vision = vision
        result.phases.append({"phase": "Vision", "status": "completed"})
        
        # Extract claims
        claims = extract_listing_claims(listing.get("listing_text", ""))
        result.claims = claims
        
        # Infer address if not provided
        if not address:
            add_log(investigation_id, "Inferring address from listing...")
            address = infer_address(listing.get("listing_text", ""))
        result.address = address
        
        # Phase 4: Permit & flood checks
        add_log(investigation_id, "Phase 4: Checking permits and flood zones...")
        permits = []
        flood = None
        
        if address:
            permits.append(permit_search_tool(address=address))
            flood = flood_check_tool(address=address)
            
            # Check permits for suspicious items
            suspicions = vision.get("suspicions", [])
            for suspicion in suspicions[:3]:
                keywords = [w for w in suspicion.lower().split() if len(w) > 4]
                for kw in keywords[:1]:
                    add_log(investigation_id, f"Checking permits for '{kw}'...")
                    permits.append(permit_search_tool(address=address, keyword=kw))
        
        result.permits = [p.__dict__ if hasattr(p, '__dict__') else p for p in permits if p]
        result.flood = flood.__dict__ if hasattr(flood, '__dict__') else flood
        result.phases.append({"phase": "Permits", "status": "completed"})
        
        # Phase 5: Generate report
        add_log(investigation_id, "Phase 5: Generating report...")
        report_data = {
            "listing": listing,
            "vision": vision,
            "claims": claims,
            "permits": permits,
            "flood": flood,
            "address": address,
        }
        report = generate_report(report_data)
        result.report = report
        result.phases.append({"phase": "Report", "status": "completed"})
        
        result.success = True
        add_log(investigation_id, "Investigation complete!")
        
    except Exception as e:
        add_log(investigation_id, f"Error: {str(e)}")
        result.error = str(e)
        result.phases.append({"phase": "Error", "status": "failed", "message": str(e)})
    
    investigations[investigation_id] = result
    return result


@app.get("/")
async def root():
    return {"message": "HomeSherlock API", "version": "1.0.0"}


@app.get("/health")
async def health():
    env_status = get_env_status()
    return {"status": "ok", "env": env_status}


@app.post("/investigate", response_model=InvestigationResult)
async def investigate(request: InvestigationRequest, background_tasks: BackgroundTasks):
    """Start a new investigation."""
    import uuid
    investigation_id = str(uuid.uuid4())[:8]
    
    # Run synchronously for now (could be async with background tasks)
    result = run_investigation(investigation_id, request.listing_url, request.address)
    return result


@app.get("/investigate/{investigation_id}")
async def get_investigation(investigation_id: str):
    """Get investigation results."""
    if investigation_id not in investigations:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return investigations[investigation_id]


@app.get("/investigate/{investigation_id}/logs")
async def get_investigation_logs(investigation_id: str):
    """Get investigation logs."""
    return {"logs": investigation_logs.get(investigation_id, [])}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
