import { useState } from 'react'
import './App.css'

const API_URL = 'http://localhost:8000'

// Icons as components
const SearchIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
  </svg>
)

const HomeIcon = () => (
  <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
  </svg>
)

const AlertIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
  </svg>
)

const CheckIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
  </svg>
)

const LoadingSpinner = () => (
  <div className="flex items-center justify-center">
    <div className="w-8 h-8 border-4 border-sherlock-500 border-t-transparent rounded-full animate-spin"></div>
  </div>
)

function App() {
  const [listingUrl, setListingUrl] = useState('')
  const [address, setAddress] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [currentPhase, setCurrentPhase] = useState('')

  const runInvestigation = async () => {
    if (!listingUrl) {
      setError('Please enter a listing URL')
      return
    }

    setLoading(true)
    setError(null)
    setResult(null)
    setCurrentPhase('Starting investigation...')

    try {
      const response = await fetch(`${API_URL}/investigate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ listing_url: listingUrl, address: address || null }),
      })

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`)
      }

      const data = await response.json()
      setResult(data)
      setCurrentPhase('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen p-4 md:p-8">
      {/* Header */}
      <header className="max-w-6xl mx-auto mb-8">
        <div className="flex items-center gap-3 mb-2">
          <div className="p-2 bg-sherlock-500/20 rounded-xl">
            <HomeIcon />
          </div>
          <h1 className="font-display text-3xl md:text-4xl font-bold bg-gradient-to-r from-white to-slate-400 bg-clip-text text-transparent">
            HomeSherlock
          </h1>
        </div>
        <p className="text-slate-400 text-lg">AI-Powered Real Estate Due Diligence</p>
        <p className="text-sherlock-400 text-sm italic mt-1">"Trust, but Verify."</p>
      </header>

      {/* Main Content */}
      <main className="max-w-6xl mx-auto">
        {/* Input Section */}
        <div className="card card-hover mb-8">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <SearchIcon />
            Start Investigation
          </h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm text-slate-400 mb-2">Listing URL</label>
              <input
                type="url"
                className="input-field"
                placeholder="https://www.redfin.com/..."
                value={listingUrl}
                onChange={(e) => setListingUrl(e.target.value)}
              />
              <p className="text-xs text-slate-500 mt-1">Works best with Redfin, Realtor.com, or Homes.com</p>
            </div>
            
            <div>
              <label className="block text-sm text-slate-400 mb-2">Property Address (optional)</label>
              <input
                type="text"
                className="input-field"
                placeholder="123 Main St, City, State ZIP"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
              />
            </div>

            <button
              onClick={runInvestigation}
              disabled={loading}
              className="btn-primary w-full flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <LoadingSpinner />
                  <span>{currentPhase || 'Investigating...'}</span>
                </>
              ) : (
                <>
                  <SearchIcon />
                  <span>Run Investigation</span>
                </>
              )}
            </button>

            {error && (
              <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-400">
                {error}
              </div>
            )}
          </div>
        </div>

        {/* Results Section */}
        {result && (
          <div className="space-y-6 animate-fade-in">
            {/* Phase Progress */}
            <div className="card">
              <h3 className="text-lg font-semibold mb-4">Investigation Progress</h3>
              <div className="flex flex-wrap gap-2">
                {result.phases?.map((phase, i) => (
                  <span
                    key={i}
                    className={phase.status === 'completed' ? 'badge-success' : 'badge-danger'}
                  >
                    {phase.phase}
                  </span>
                ))}
              </div>
            </div>

            {/* Images & Findings Grid */}
            <div className="grid md:grid-cols-2 gap-6">
              {/* Images */}
              <div className="card">
                <h3 className="text-lg font-semibold mb-4">📸 Property Photos</h3>
                <div className="grid grid-cols-2 gap-3">
                  {result.listing?.images?.slice(0, 6).map((img, i) => (
                    <img
                      key={i}
                      src={img}
                      alt={`Property ${i + 1}`}
                      className="rounded-lg object-cover h-32 w-full hover:scale-105 transition-transform cursor-pointer"
                      onClick={() => window.open(img, '_blank')}
                    />
                  ))}
                  {(!result.listing?.images || result.listing.images.length === 0) && (
                    <p className="text-slate-500 col-span-2">No images available</p>
                  )}
                </div>
              </div>

              {/* Findings */}
              <div className="card">
                <h3 className="text-lg font-semibold mb-4">👁️ Visual Analysis</h3>
                
                {result.vision?.findings?.length > 0 && (
                  <div className="mb-4">
                    <h4 className="text-sm text-slate-400 mb-2">Findings</h4>
                    <ul className="space-y-2">
                      {result.vision.findings.map((f, i) => (
                        <li key={i} className="flex items-start gap-2 text-sm">
                          <CheckIcon />
                          <span>{f}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {result.vision?.suspicions?.length > 0 && (
                  <div>
                    <h4 className="text-sm text-slate-400 mb-2">⚠️ Suspicions</h4>
                    <ul className="space-y-2">
                      {result.vision.suspicions.map((s, i) => (
                        <li key={i} className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-3 text-amber-300 text-sm flex items-start gap-2">
                          <AlertIcon />
                          <span>{s}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {(!result.vision?.findings?.length && !result.vision?.suspicions?.length) && (
                  <p className="text-slate-500">No visual analysis available</p>
                )}
              </div>
            </div>

            {/* Claims & Permits */}
            <div className="grid md:grid-cols-2 gap-6">
              {/* Claims */}
              <div className="card">
                <h3 className="text-lg font-semibold mb-4">📝 Listing Claims</h3>
                {result.claims?.length > 0 ? (
                  <ul className="space-y-2">
                    {result.claims.map((c, i) => (
                      <li key={i} className="text-sm text-slate-300 border-l-2 border-sherlock-500 pl-3">
                        {c}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-slate-500">No claims extracted</p>
                )}
              </div>

              {/* Flood Zone */}
              <div className="card">
                <h3 className="text-lg font-semibold mb-4">🌊 Flood & Location</h3>
                {result.address && (
                  <p className="text-sm text-slate-300 mb-3">
                    <span className="text-slate-500">Address:</span> {result.address}
                  </p>
                )}
                {result.flood && (
                  <div className={`p-3 rounded-lg ${
                    result.flood.flood_zone === 'X' ? 'bg-emerald-500/10 border border-emerald-500/30 text-emerald-400' :
                    result.flood.flood_zone?.startsWith('A') ? 'bg-red-500/10 border border-red-500/30 text-red-400' :
                    'bg-slate-700 text-slate-300'
                  }`}>
                    <span className="font-semibold">Flood Zone: </span>
                    {result.flood.flood_zone || 'Unknown'}
                  </div>
                )}
              </div>
            </div>

            {/* Report */}
            {result.report && (
              <div className="card">
                <h3 className="text-lg font-semibold mb-4">📋 Due Diligence Report</h3>
                <div className="prose prose-invert prose-sm max-w-none">
                  <div className="bg-slate-900/50 rounded-xl p-6 whitespace-pre-wrap text-slate-300 text-sm leading-relaxed">
                    {result.report}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="max-w-6xl mx-auto mt-16 pt-8 border-t border-slate-700/50 text-center text-slate-500 text-sm">
        <p>HomeSherlock — Protecting buyers from lemons since 2026</p>
      </footer>
    </div>
  )
}

export default App
