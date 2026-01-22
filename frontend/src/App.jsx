import { useState } from 'react'
import './App.css'

const API_URL = 'http://localhost:8000'

// Icons as components with inline styles
const SearchIcon = () => (
  <svg style={{width: '20px', height: '20px'}} fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
  </svg>
)

const HomeIcon = () => (
  <svg style={{width: '24px', height: '24px'}} fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
  </svg>
)

const AlertIcon = () => (
  <svg style={{width: '18px', height: '18px', flexShrink: 0}} fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
  </svg>
)

const CheckIcon = () => (
  <svg style={{width: '18px', height: '18px', flexShrink: 0, color: '#34d399'}} fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
  </svg>
)

const LoadingSpinner = () => (
  <div style={{width: '24px', height: '24px', border: '3px solid rgba(14,165,233,0.3)', borderTopColor: '#0ea5e9', borderRadius: '50%', animation: 'spin 1s linear infinite'}}></div>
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
    <div style={{minHeight: '100vh', padding: '2rem'}}>
      {/* Header */}
      <header style={{maxWidth: '1200px', margin: '0 auto 2rem'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem'}}>
          <div style={{padding: '0.5rem', background: 'rgba(14,165,233,0.2)', borderRadius: '0.75rem'}}>
            <HomeIcon />
          </div>
          <h1 style={{fontFamily: "'Playfair Display', serif", fontSize: '2rem', fontWeight: 'bold', background: 'linear-gradient(to right, white, #94a3b8)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent'}}>
            HomeSherlock
          </h1>
        </div>
        <p style={{color: '#94a3b8', fontSize: '1.125rem'}}>AI-Powered Real Estate Due Diligence</p>
        <p style={{color: '#0ea5e9', fontSize: '0.875rem', fontStyle: 'italic', marginTop: '0.25rem'}}>"Trust, but Verify."</p>
      </header>

      {/* Main Content */}
      <main style={{maxWidth: '1200px', margin: '0 auto'}}>
        {/* Input Section */}
        <div className="card card-hover" style={{marginBottom: '2rem'}}>
          <h2 style={{fontSize: '1.25rem', fontWeight: '600', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem'}}>
            <SearchIcon />
            Start Investigation
          </h2>
          
          <div style={{display: 'flex', flexDirection: 'column', gap: '1rem'}}>
            <div>
              <label style={{display: 'block', fontSize: '0.875rem', color: '#94a3b8', marginBottom: '0.5rem'}}>Listing URL</label>
              <input
                type="url"
                className="input-field"
                placeholder="https://www.redfin.com/..."
                value={listingUrl}
                onChange={(e) => setListingUrl(e.target.value)}
              />
              <p style={{fontSize: '0.75rem', color: '#64748b', marginTop: '0.25rem'}}>Works best with Redfin, Realtor.com, or Homes.com</p>
            </div>
            
            <div>
              <label style={{display: 'block', fontSize: '0.875rem', color: '#94a3b8', marginBottom: '0.5rem'}}>Property Address (optional)</label>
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
              className="btn-primary"
              style={{width: '100%'}}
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
              <div style={{background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', borderRadius: '0.75rem', padding: '1rem', color: '#f87171'}}>
                {error}
              </div>
            )}
          </div>
        </div>

        {/* Results Section */}
        {result && (
          <div style={{display: 'flex', flexDirection: 'column', gap: '1.5rem'}} className="animate-fade-in">
            {/* Phase Progress */}
            <div className="card">
              <h3 style={{fontSize: '1.125rem', fontWeight: '600', marginBottom: '1rem'}}>Investigation Progress</h3>
              <div style={{display: 'flex', flexWrap: 'wrap', gap: '0.5rem'}}>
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
            <div style={{display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.5rem'}}>
              {/* Images */}
              <div className="card">
                <h3 style={{fontSize: '1.125rem', fontWeight: '600', marginBottom: '1rem'}}>📸 Property Photos</h3>
                <div style={{display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.75rem'}}>
                  {result.listing?.images?.slice(0, 6).map((img, i) => (
                    <img
                      key={i}
                      src={img}
                      alt={`Property ${i + 1}`}
                      style={{borderRadius: '0.5rem', objectFit: 'cover', height: '100px', width: '100%', cursor: 'pointer', transition: 'transform 0.2s'}}
                      onClick={() => window.open(img, '_blank')}
                      onMouseOver={(e) => e.target.style.transform = 'scale(1.05)'}
                      onMouseOut={(e) => e.target.style.transform = 'scale(1)'}
                    />
                  ))}
                  {(!result.listing?.images || result.listing.images.length === 0) && (
                    <p style={{color: '#64748b', gridColumn: 'span 2'}}>No images available</p>
                  )}
                </div>
              </div>

              {/* Findings */}
              <div className="card">
                <h3 style={{fontSize: '1.125rem', fontWeight: '600', marginBottom: '1rem'}}>👁️ Visual Analysis</h3>
                
                {result.vision?.findings?.length > 0 && (
                  <div style={{marginBottom: '1rem'}}>
                    <h4 style={{fontSize: '0.875rem', color: '#94a3b8', marginBottom: '0.5rem'}}>Findings</h4>
                    <ul style={{listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '0.5rem'}}>
                      {result.vision.findings.map((f, i) => (
                        <li key={i} style={{display: 'flex', alignItems: 'flex-start', gap: '0.5rem', fontSize: '0.875rem'}}>
                          <CheckIcon />
                          <span>{f}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {result.vision?.suspicions?.length > 0 && (
                  <div>
                    <h4 style={{fontSize: '0.875rem', color: '#94a3b8', marginBottom: '0.5rem'}}>⚠️ Suspicions</h4>
                    <ul style={{listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '0.5rem'}}>
                      {result.vision.suspicions.map((s, i) => (
                        <li key={i} style={{background: 'rgba(245,158,11,0.1)', border: '1px solid rgba(245,158,11,0.3)', borderRadius: '0.5rem', padding: '0.75rem', color: '#fbbf24', fontSize: '0.875rem', display: 'flex', alignItems: 'flex-start', gap: '0.5rem'}}>
                          <AlertIcon />
                          <span>{s}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {(!result.vision?.findings?.length && !result.vision?.suspicions?.length) && (
                  <p style={{color: '#64748b'}}>No visual analysis available</p>
                )}
              </div>
            </div>

            {/* Claims & Flood */}
            <div style={{display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.5rem'}}>
              {/* Claims */}
              <div className="card">
                <h3 style={{fontSize: '1.125rem', fontWeight: '600', marginBottom: '1rem'}}>📝 Listing Claims</h3>
                {result.claims?.length > 0 ? (
                  <ul style={{listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '0.5rem'}}>
                    {result.claims.map((c, i) => (
                      <li key={i} style={{fontSize: '0.875rem', color: '#cbd5e1', borderLeft: '2px solid #0ea5e9', paddingLeft: '0.75rem'}}>
                        {c}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p style={{color: '#64748b'}}>No claims extracted</p>
                )}
              </div>

              {/* Flood Zone */}
              <div className="card">
                <h3 style={{fontSize: '1.125rem', fontWeight: '600', marginBottom: '1rem'}}>🌊 Flood & Location</h3>
                {result.address && (
                  <p style={{fontSize: '0.875rem', color: '#cbd5e1', marginBottom: '0.75rem'}}>
                    <span style={{color: '#64748b'}}>Address:</span> {result.address}
                  </p>
                )}
                {result.flood && (
                  <div style={{
                    padding: '0.75rem',
                    borderRadius: '0.5rem',
                    background: result.flood.flood_zone === 'X' ? 'rgba(16,185,129,0.1)' : 
                               result.flood.flood_zone?.startsWith('A') ? 'rgba(239,68,68,0.1)' : 'rgba(71,85,105,0.5)',
                    border: result.flood.flood_zone === 'X' ? '1px solid rgba(16,185,129,0.3)' :
                           result.flood.flood_zone?.startsWith('A') ? '1px solid rgba(239,68,68,0.3)' : '1px solid rgba(71,85,105,0.5)',
                    color: result.flood.flood_zone === 'X' ? '#34d399' :
                          result.flood.flood_zone?.startsWith('A') ? '#f87171' : '#cbd5e1'
                  }}>
                    <span style={{fontWeight: '600'}}>Flood Zone: </span>
                    {result.flood.flood_zone || 'Unknown'}
                  </div>
                )}
              </div>
            </div>

            {/* Report */}
            {result.report && (
              <div className="card">
                <h3 style={{fontSize: '1.125rem', fontWeight: '600', marginBottom: '1rem'}}>📋 Due Diligence Report</h3>
                <div style={{background: 'rgba(15,23,42,0.5)', borderRadius: '0.75rem', padding: '1.5rem', whiteSpace: 'pre-wrap', color: '#cbd5e1', fontSize: '0.875rem', lineHeight: '1.7'}}>
                  {result.report}
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {/* Footer */}
      <footer style={{maxWidth: '1200px', margin: '4rem auto 0', paddingTop: '2rem', borderTop: '1px solid rgba(51,65,85,0.5)', textAlign: 'center', color: '#64748b', fontSize: '0.875rem'}}>
        <p>HomeSherlock — Protecting buyers from lemons since 2026</p>
      </footer>
    </div>
  )
}

export default App
