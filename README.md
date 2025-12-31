# EcoVoice Landing + API (React + FastAPI)

## 1) Frontend (React + Vite + Tailwind)
```bash
cd frontend
npm install
npm run dev
```

> If backend runs on a different URL, set:
```bash
# frontend/.env
VITE_API_URL=http://localhost:8000
```

## 2) Backend (FastAPI)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
./run.sh
```

API:
- GET /health
- POST /api/contact  (name, email, organization?, message)

## Notes
- Single page smooth scroll landing site
- Mobile-first layout
- Eco green theme
- CTA buttons: Report an Issue, Partner with EcoVoice, Request a Demo, Contact Us
