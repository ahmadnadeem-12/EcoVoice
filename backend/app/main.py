from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime, timezone
from typing import Optional, List
import json
import os
import uuid

app = FastAPI(
    title="EcoVoice API",
    version="1.0.0",
    description="AI-Powered Environmental Reporter Backend API"
)

# Allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage (replace with database in production)
CONTACTS_DB: List[dict] = []
REPORTS_DB: List[dict] = []
UPLOADS_DIR = "uploads"

# Create uploads directory
os.makedirs(UPLOADS_DIR, exist_ok=True)

# ========== Models ==========

class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    organization: Optional[str] = Field(default=None, max_length=140)
    message: str = Field(min_length=1, max_length=4000)

class ContactOut(BaseModel):
    id: str
    name: str
    email: str
    organization: Optional[str]
    message: str
    created_at: str
    status: str

class ReportIn(BaseModel):
    reporter_name: Optional[str] = Field(default="Anonymous", max_length=100)
    reporter_phone: Optional[str] = Field(default=None, max_length=20)
    description: str = Field(min_length=10, max_length=5000)
    location: str = Field(min_length=2, max_length=200)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    incident_type: str = Field(min_length=2, max_length=100)
    language: str = Field(default="en", max_length=10)

class ReportOut(BaseModel):
    id: str
    reporter_name: str
    description: str
    location: str
    latitude: Optional[float]
    longitude: Optional[float]
    incident_type: str
    language: str
    trust_score: int
    status: str
    ai_classification: Optional[str]
    photo_urls: List[str]
    created_at: str
    updated_at: str

class StatsOut(BaseModel):
    total_reports: int
    verified_reports: int
    pending_reports: int
    resolved_reports: int
    total_contacts: int
    incident_types: dict

# ========== Health & Info ==========

@app.get("/health")
def health():
    return {
        "ok": True,
        "service": "ecovoice-api",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/api/info")
def info():
    return {
        "name": "EcoVoice",
        "tagline": "Voice. Photos. Real Action. No Barriers.",
        "description": "AI-Powered Environmental Reporting for Underserved Communities",
        "version": "1.0.0",
        "supported_languages": ["en", "fil", "ceb"],
        "incident_types": [
            "Illegal Dumping",
            "Water Pollution",
            "Air Pollution",
            "Illegal Logging",
            "Wildlife Crime",
            "Land Degradation",
            "Coastal Damage",
            "Other"
        ]
    }

# ========== Contact Endpoints ==========

@app.post("/api/contact", response_model=ContactOut)
def create_contact(payload: ContactIn):
    """Submit a contact/inquiry form"""
    contact = {
        "id": str(uuid.uuid4()),
        "name": payload.name,
        "email": payload.email,
        "organization": payload.organization,
        "message": payload.message,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "new"
    }
    CONTACTS_DB.append(contact)
    return ContactOut(**contact)

@app.get("/api/contacts", response_model=List[ContactOut])
def get_contacts():
    """Get all contacts (admin endpoint)"""
    return [ContactOut(**c) for c in CONTACTS_DB]

@app.get("/api/contacts/{contact_id}", response_model=ContactOut)
def get_contact(contact_id: str):
    """Get a specific contact by ID"""
    for c in CONTACTS_DB:
        if c["id"] == contact_id:
            return ContactOut(**c)
    raise HTTPException(status_code=404, detail="Contact not found")

# ========== Report Endpoints ==========

@app.post("/api/reports", response_model=ReportOut)
def create_report(payload: ReportIn):
    """Submit an environmental incident report"""
    # Simulate AI classification based on incident type
    ai_classifications = {
        "Illegal Dumping": "waste_disposal_violation",
        "Water Pollution": "water_contamination",
        "Air Pollution": "air_quality_violation",
        "Illegal Logging": "deforestation",
        "Wildlife Crime": "wildlife_violation",
        "Land Degradation": "land_use_violation",
        "Coastal Damage": "marine_violation",
    }
    
    # Calculate trust score (simulated - in production use AI)
    trust_score = 75
    if payload.latitude and payload.longitude:
        trust_score += 10  # GPS verified
    if len(payload.description) > 100:
        trust_score += 5  # Detailed description
    if payload.reporter_phone:
        trust_score += 5  # Contact provided
    trust_score = min(trust_score, 100)
    
    report = {
        "id": str(uuid.uuid4()),
        "reporter_name": payload.reporter_name or "Anonymous",
        "reporter_phone": payload.reporter_phone,
        "description": payload.description,
        "location": payload.location,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "incident_type": payload.incident_type,
        "language": payload.language,
        "trust_score": trust_score,
        "status": "pending_verification",
        "ai_classification": ai_classifications.get(payload.incident_type, "other"),
        "photo_urls": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    REPORTS_DB.append(report)
    return ReportOut(**report)

@app.get("/api/reports", response_model=List[ReportOut])
def get_reports(status: Optional[str] = None, incident_type: Optional[str] = None):
    """Get all reports with optional filters"""
    reports = REPORTS_DB.copy()
    
    if status:
        reports = [r for r in reports if r["status"] == status]
    if incident_type:
        reports = [r for r in reports if r["incident_type"] == incident_type]
    
    return [ReportOut(**r) for r in reports]

@app.get("/api/reports/{report_id}", response_model=ReportOut)
def get_report(report_id: str):
    """Get a specific report by ID"""
    for r in REPORTS_DB:
        if r["id"] == report_id:
            return ReportOut(**r)
    raise HTTPException(status_code=404, detail="Report not found")

@app.patch("/api/reports/{report_id}/status")
def update_report_status(report_id: str, status: str):
    """Update report status (admin endpoint)"""
    valid_statuses = ["pending_verification", "verified", "in_progress", "resolved", "rejected"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    for r in REPORTS_DB:
        if r["id"] == report_id:
            r["status"] = status
            r["updated_at"] = datetime.now(timezone.utc).isoformat()
            return {"ok": True, "report_id": report_id, "new_status": status}
    
    raise HTTPException(status_code=404, detail="Report not found")

@app.post("/api/reports/{report_id}/photos")
async def upload_report_photo(report_id: str, file: UploadFile = File(...)):
    """Upload a photo for a report"""
    for r in REPORTS_DB:
        if r["id"] == report_id:
            # Save file
            file_ext = file.filename.split(".")[-1] if file.filename else "jpg"
            file_name = f"{report_id}_{uuid.uuid4()}.{file_ext}"
            file_path = os.path.join(UPLOADS_DIR, file_name)
            
            content = await file.read()
            with open(file_path, "wb") as f:
                f.write(content)
            
            # Add to report
            photo_url = f"/uploads/{file_name}"
            r["photo_urls"].append(photo_url)
            r["trust_score"] = min(r["trust_score"] + 5, 100)  # Increase trust score
            r["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            return {
                "ok": True,
                "photo_url": photo_url,
                "new_trust_score": r["trust_score"]
            }
    
    raise HTTPException(status_code=404, detail="Report not found")

# ========== Statistics ==========

@app.get("/api/stats", response_model=StatsOut)
def get_stats():
    """Get system statistics"""
    # Count by status
    pending = sum(1 for r in REPORTS_DB if r["status"] == "pending_verification")
    verified = sum(1 for r in REPORTS_DB if r["status"] == "verified")
    resolved = sum(1 for r in REPORTS_DB if r["status"] == "resolved")
    
    # Count by incident type
    incident_types = {}
    for r in REPORTS_DB:
        t = r["incident_type"]
        incident_types[t] = incident_types.get(t, 0) + 1
    
    return StatsOut(
        total_reports=len(REPORTS_DB),
        verified_reports=verified,
        pending_reports=pending,
        resolved_reports=resolved,
        total_contacts=len(CONTACTS_DB),
        incident_types=incident_types
    )

# ========== Voice Processing (Placeholder) ==========

@app.post("/api/voice/transcribe")
async def transcribe_voice(file: UploadFile = File(...), language: str = Form(default="fil")):
    """Transcribe voice recording to text (placeholder - integrate Whisper in production)"""
    # In production, use OpenAI Whisper or similar
    return {
        "ok": True,
        "language": language,
        "text": "[Voice transcription would appear here - integrate Whisper API]",
        "confidence": 0.85,
        "note": "This is a placeholder. Integrate OpenAI Whisper for production."
    }

# ========== AI Analysis (Placeholder) ==========

@app.post("/api/ai/analyze-image")
async def analyze_image(file: UploadFile = File(...)):
    """Analyze an image for environmental violations (placeholder)"""
    return {
        "ok": True,
        "detections": [
            {"label": "waste_pile", "confidence": 0.92},
            {"label": "water_discoloration", "confidence": 0.78}
        ],
        "suggested_incident_type": "Illegal Dumping",
        "note": "This is a placeholder. Integrate YOLOv8/CLIP for production."
    }

# ========== Demo Data ==========

@app.post("/api/demo/populate")
def populate_demo_data():
    """Populate with sample data for demo purposes"""
    sample_reports = [
        {
            "reporter_name": "Juan Dela Cruz",
            "description": "May illegal dumping po dito malapit sa ilog. Mabaho at kulay itim ang tubig. Maraming basura na plastic at nakalagay sa gilid ng kalsada.",
            "location": "Barangay San Miguel, Quezon City",
            "latitude": 14.6507,
            "longitude": 121.0500,
            "incident_type": "Illegal Dumping",
            "language": "fil"
        },
        {
            "reporter_name": "Maria Santos",
            "description": "Oil spill observed near the shore. Dead fish washing up on the beach. Strong chemical smell in the area.",
            "location": "Coastal Road, Manila Bay",
            "latitude": 14.5500,
            "longitude": 120.9689,
            "incident_type": "Water Pollution",
            "language": "en"
        },
        {
            "reporter_name": "Anonymous",
            "description": "Pabrika nga nagpadaghan ug aso. Lisod na kaayo mogininhawa dinhi. Kada gabii grabe ang usok.",
            "location": "Industrial Zone, Cebu City",
            "latitude": 10.3157,
            "longitude": 123.8854,
            "incident_type": "Air Pollution",
            "language": "ceb"
        }
    ]
    
    for report_data in sample_reports:
        payload = ReportIn(**report_data)
        create_report(payload)
    
    sample_contacts = [
        {
            "name": "NGO Partner",
            "email": "partner@ngo.org",
            "organization": "Environmental Watch PH",
            "message": "We would like to partner with EcoVoice for our community cleanup programs."
        },
        {
            "name": "LGU Representative",
            "email": "environment@lgu.gov.ph",
            "organization": "Quezon City Environment Office",
            "message": "Interested in integrating EcoVoice for our environmental hotline."
        }
    ]
    
    for contact_data in sample_contacts:
        payload = ContactIn(**contact_data)
        create_contact(payload)
    
    return {
        "ok": True,
        "message": "Demo data populated",
        "reports_created": len(sample_reports),
        "contacts_created": len(sample_contacts)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
