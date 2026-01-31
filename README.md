# HomeSherlock 🔍🏠

**AI-powered real estate due diligence agent** that automatically investigates property listings to uncover hidden issues, unpermitted work, and potential red flags.

> _"Trust, but Verify."_

## 🌟 Features

- **🎨 Visual AI Analysis**: Uses Gemini Vision to analyze property photos and identify suspicious renovations, material issues, and potential code violations
- **🔍 Automated Web Scraping**: Extracts listing data, images, and documents from Redfin, Zillow, and Realtor.com
- **📜 Permit Verification**: Searches BuildZoom and public records to verify renovation claims
- **🌊 Flood Risk Assessment**: Checks FEMA flood zones and Open-Meteo data
- **📊 Comprehensive Reports**: Generates detailed due diligence reports with findings, suspicions, and red flags
- **⚡ Modern Stack**: FastAPI backend + React frontend with hot-reload development

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      React Frontend                      │
│                    (Vite + TailwindCSS)                  │
└─────────────────────────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────┐
│                    FastAPI Backend                       │
│                  (Python + Pydantic)                     │
└─────────────────────────────────────────────────────────┘
                           ▼
        ┌──────────────┬──────────────┬──────────────┐
        ▼              ▼              ▼              ▼
   ┌────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐
   │ Gemini │    │Firecrawl│    │ Serper  │    │  FEMA   │
   │ Vision │    │ Scraper │    │ Search  │    │ Flood   │
   └────────┘    └─────────┘    └─────────┘    └─────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- Docker & Docker Compose (for Firecrawl)

### 1. Clone the Repository

```bash
git clone <your-repo>
cd homeSherlock
```

### 2. Set Up Environment Variables

Create a `.env` file in the project root:

```bash
# Required
GEMINI_API_KEY=your_gemini_api_key_here

# Optional (can use self-hosted alternatives)
FIRECRAWL_API_KEY=your_firecrawl_key_here
FIRECRAWL_BASE_URL=http://localhost:3002  # For self-hosted Firecrawl
SERPER_API_KEY=your_serper_key_here

# Model Configuration
GEMINI_MODEL=gemini-3-flash-preview
```

### 3. Deploy Firecrawl Locally (Optional)

If you don't have a Firecrawl API key, you can run it locally:

```bash
cd /work/firecrawl
docker compose up -d
```

Verify it's running:

```bash
curl http://localhost:3002/test
```

### 4. Install Dependencies

**Backend:**

```bash
pip install -r requirements.txt
cd backend
pip install -r requirements.txt
```

**Frontend:**

```bash
cd frontend
npm install
```

### 5. Run the Application

Use the provided dev script to run both backend and frontend with hot-reload:

```bash
./dev.sh
```

Or manually:

```bash
# Terminal 1 - Backend
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 - Frontend
cd frontend
npm run dev
```

### 6. Open the Application

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## 📖 Usage

1. **Enter a listing URL** (Redfin, Realtor.com, or Zillow)
2. **Click "Investigate"**
3. **Review the analysis**:
   - 📸 Property photos
   - 🔎 AI visual analysis findings
   - ⚠️ Suspicions and red flags
   - 📋 Listing claims verification
   - 📜 Permit history (if Serper API configured)
   - 🌊 Flood risk data
   - 📄 Generated due diligence report

## 🛠️ Configuration

### API Keys

**Gemini API Key (Required)**

Get from: https://aistudio.google.com/apikey

**Firecrawl API Key (Optional)**

- Sign up at: https://firecrawl.dev
- Or self-host using Docker (see Quick Start)

**Serper API Key (Optional)**

Get from: https://serper.dev (for permit searches)

### Model Selection

You can change the Gemini model in `.env`:

```bash
GEMINI_MODEL=gemini-3-flash-preview  # Fast, cost-effective
# GEMINI_MODEL=gemini-3-pro-preview  # More accurate, slower
```

## 🔧 Development

### Project Structure

```
homeSherlock/
├── backend/
│   ├── main.py           # FastAPI application
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx       # React main component
│   │   └── index.css     # Styles
│   ├── package.json
│   └── vite.config.js
├── tools.py              # Core analysis logic
├── dev.sh                # Development launcher
├── .env                  # Environment variables (not committed)
└── README.md
```

### Running Tests

```bash
# Backend tests (if available)
pytest

# Frontend tests
cd frontend
npm test
```

### Hot Reload

The `dev.sh` script automatically enables hot-reload for both frontend and backend. Changes to code will be reflected immediately without restart.

### Git Workflow

This project uses selective commits (no blanket `git add -A`):

```bash
git add <specific-files>
git commit -m "Brief description" --author="Your Name <your.email@example.com>"
```

## 🎯 Use Cases

- **Home Buyers**: Verify listing claims before making an offer
- **Real Estate Agents**: Pre-screen properties for clients
- **Home Inspectors**: Get preliminary red flags to focus on
- **Property Investors**: Identify potential renovation risks

## 🚨 Known Issues

- **Zillow Bot Protection**: Zillow may block scraping attempts. Use Redfin or Realtor.com URLs instead.
- **Rate Limits**: Gemini free tier has API rate limits. Implement retry logic with exponential backoff.
- **SVG Images**: Cannot be processed by Gemini Vision - automatically filtered out.

## 🗺️ Roadmap

- [ ] Add support for more listing sites
- [ ] Implement user authentication
- [ ] Save investigation history
- [ ] Export reports to PDF
- [ ] Multi-property comparison
- [ ] Mobile app

## 📜 License

MIT License

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 🙏 Acknowledgments

- **Gemini Vision** for multimodal AI analysis
- **Firecrawl** for robust web scraping
- **BuildZoom** for permit data
- **FEMA** for flood zone data

---

Built with ❤️ for safer real estate transactions
