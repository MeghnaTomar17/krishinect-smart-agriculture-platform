import { useState } from 'react';
import { Link } from 'react-router-dom';
import BrandLogo from '../components/common/BrandLogo';
import './Landing.css';

const modules = [
  ['Crop Recommendation', 'Explore crop suitability from soil nutrients and environmental inputs.', 'Soil & climate inputs', 'Qualified recommendation'],
  ['Fertilizer Recommendation', 'Compare fertilizer recommendations for supported crop and soil inputs.', 'N · P · K', 'Qualified recommendation'],
  ['Plant Disease Detection', 'Classify supported plant-leaf images and examine model attention.', 'Leaf image → Classification → Grad-CAM', 'Image classification'],
  ['Historical Regional Yield Estimation', 'Explore historical district-level crop yield estimates, not current-season farm predictions.', 'District · Crop · Historical year', 'Historical regional estimate'],
  ['Next-Day Soil Moisture Estimation', 'Use the latest measured moisture as a persistence-based next-day reference, not an irrigation prescription.', 'Latest measurement → Next day', 'Persistence baseline'],
  ['Historical Market Price Intelligence', 'Explore 50 supported historical market series and observed price trends. This module provides historical intelligence, not future-price forecasts.', 'Market · Variety · Grade · Date', 'Historical research'],
];

const links = [['Platform', '#platform'], ['Intelligence', '#intelligence'], ['For Farmers', '#farmers'], ['For Buyers', '#buyers']];

function FieldPreview() {
  return <div className="landing-field-preview">
    <div className="landing-field-map" role="img" aria-label="Illustrative agricultural field boundary schematic, not actual coordinates">
      <span className="landing-field-shape landing-field-shape--one"/><span className="landing-field-shape landing-field-shape--two"/><span className="landing-field-shape landing-field-shape--three"/>
      <span className="landing-field-pin" aria-hidden="true"/><span className="landing-map-label">Field boundary</span>
    </div>
    <div className="landing-preview-meta"><span><i/> Drawn boundary</span><span>Illustrative view · no coordinates</span></div>
  </div>;
}

function MarketPreview() {
  return <div className="landing-market-preview">{/* Keyboard users must be able to scroll the table region. */}
    {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
    <div className="landing-table-scroll" tabIndex={0} role="region" aria-label="Example official market observations">
    <table><thead><tr><th>Market</th><th>Commodity</th><th>INR/qtl</th></tr></thead><tbody>
      <tr><td>Beri APMC</td><td>Paddy (Basmati)</td><td>5,600</td></tr><tr><td>Gohana APMC</td><td>Apple</td><td>8,000</td></tr><tr><td>Gohana APMC</td><td>Banana</td><td>2,200</td></tr>
    </tbody></table>
  </div><p>Haryana · Observed 28 Dec 2026 · <a href="https://data.gov.in/resource/variety-wise-daily-market-prices-data-commodity">AGMARKNET / data.gov.in</a></p></div>;
}

function IntelligencePreview() {
  return <div className="landing-decision-preview"><span>Soil & climate</span><span>Plant image</span><span>Field context</span><div>Explore agricultural intelligence</div><small>Understand the output and its limits</small></div>;
}

export default function Landing() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [showPrivatePreview, setShowPrivatePreview] = useState(import.meta.env.DEV);
  return <main className="terrain-landing landing-enhanced">
    <a className="skip-link" href="#platform">Skip to platform information</a>
    <header className="landing-header">
      <div className="landing-header-inner"><BrandLogo to="/" variant="dark"/>
        <button type="button" className="landing-menu" aria-expanded={menuOpen} aria-controls="landing-navigation" onClick={() => setMenuOpen(open => !open)}>{menuOpen ? 'Close menu' : 'Menu'}</button>
        <nav id="landing-navigation" className={menuOpen ? 'landing-navigation is-open' : 'landing-navigation'} aria-label="Public navigation">
          {links.map(([label, href]) => <a key={href} href={href} onClick={() => setMenuOpen(false)}>{label}</a>)}
          <Link to="/marketplace">Marketplace</Link><Link className="landing-signin" to="/login">Sign In</Link>
        </nav>
      </div>
    </header>
    <section className="terrain-landing-hero" aria-labelledby="landing-title">
      <div className="terrain-hero-copy"><h1 id="landing-title">Rooted in nature.<br/>Driven by intelligence.</h1><p>AI-powered agricultural intelligence, geospatial field management and agricultural commerce. One connected workspace from the land you cultivate to the markets you explore.</p><div className="terrain-hero-actions"><Link className="terrain-action terrain-action--sprout" to="/register">Create your account <span aria-hidden="true">→</span></Link><Link className="terrain-action terrain-action--outline" to="/marketplace">Explore marketplace</Link></div></div>
      <p className="terrain-image-caption">Illustrative agricultural landscape</p>
    </section>
    <section className="landing-metrics" aria-label="Platform highlights">
      <div><strong>6</strong><span>Intelligence modules</span></div><div><strong>27</strong><span>States & union territories</span></div><div><strong>283</strong><span>Mandi commodities at launch</span></div><div><strong>2</strong><span>Farmer & buyer workspaces</span></div>
      <p>Market coverage: 30,341 official observations verified at launch (28–29 December 2026), with daily updates.</p>
    </section>
    <section id="platform" className="landing-section">
      <div className="landing-section-heading"><h2>From field to market.</h2><p>A connected workspace for the people who grow, manage and source agricultural produce.</p></div>
      <div className="landing-three">
        <article><FieldPreview/><h3>Understand your land</h3><p>Map field boundaries and maintain the records that describe each field over time.</p></article>
        <article><IntelligencePreview/><h3>Make informed decisions</h3><p>Review recommendations and research estimates with their supported scope clearly stated.</p></article>
        <article><MarketPreview/><h3>Connect to the market</h3><p>Discover dated mandi prices, nearby markets and actual produce listings.</p></article>
      </div>
    </section>
    <section id="intelligence" className="landing-section landing-intelligence">
      <div className="landing-section-heading"><h2>Agricultural intelligence, in context.</h2><p>Six distinct tools, each with transparent evidence and limitations.</p></div>
      <div className="landing-module-grid">{modules.map(([name, description, flow, status], index) => <article className={'landing-module landing-module--' + (index + 1)} key={name}><div className="landing-module-label"><span>{String(index + 1).padStart(2, '0')}</span><span>{status}</span></div><h3 id={'module-' + (index + 1)}>{name}</h3><p>{description}</p><div className="landing-module-flow">{flow}</div></article>)}</div>
    </section>
    <section className="landing-section landing-split" id="geospatial">
      <div><h2>See your fields in context.</h2><p>Work with interactive field mapping, polygon boundaries and area measurements alongside the records that matter.</p><ul className="landing-feature-list"><li>Crop cycles and soil readings</li><li>Geotagged plant disease observations</li><li>Field-linked intelligence history</li><li>Field-specific weather context</li></ul></div>
      <div className="landing-geo-preview"><FieldPreview/><aside><strong>Field records</strong><span>Boundary & area</span><span>Crop cycles</span><span>Soil readings</span><span>Disease observations</span><span>Intelligence history</span></aside></div>
    </section>
    <section className="landing-section landing-plant landing-split">
      <div><h2>Look beyond the label.</h2><p>Plant disease classification uses supported leaf images. Grad-CAM highlights parts of an image that influenced the classifier and can help you explore its behavior.</p><p>The attention map does not prove a diagnosis. The local validation example includes a correct and an incorrect classification.</p></div>
      {showPrivatePreview ? <figure><img src="/private-preview/gradcam-validation.png" width="1280" height="1152" loading="lazy" onError={() => setShowPrivatePreview(false)} alt="Validation leaf photographs with model attention heatmaps, including correct and incorrect classifications"/><figcaption>Existing CNN validation figure (local portfolio preview). Images: <a href="https://github.com/spMohanty/PlantVillage-Dataset">PlantVillage (Hughes, Salathe and Mohanty)</a>, <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>; research illustration, not diagnostic evidence.</figcaption></figure> : <div className="landing-plant-public-note"><h3>How model attention works</h3><p>Grad-CAM highlights regions that influence a trained classifier. A highlighted region is not proof of disease, and a confident prediction can still be incorrect.</p><p>Validation imagery is not distributed in the public release. Research source: <a href="https://github.com/spMohanty/PlantVillage-Dataset">PlantVillage (CC BY-SA 3.0)</a>.</p></div>}
    </section>
    <section className="landing-section landing-split" id="markets">
      <div><h2>Price intelligence with a source and a date.</h2><p>Explore official AGMARKNET observations by commodity and geography, find nearby markets within supported coverage, and discover agricultural listings.</p><p>Official market observations synchronize automatically every day at 8 PM IST through India API, with source attribution and freshness information. Historical market intelligence remains separate from daily operational prices.</p><Link className="landing-text-link" to="/marketplace">Explore the marketplace →</Link></div><MarketPreview/>
    </section>
    <section className="landing-section landing-connected">
      <div className="landing-section-heading"><h2>One connected agricultural workspace.</h2><p>From field records and weather to knowledge, trading and conversations.</p></div>
      <div className="landing-three"><article><h3>Plan</h3><p>Field-specific weather, crop cycles, soil readings and the Knowledge Hub.</p></article><article><h3>Explore</h3><p>Intelligence results and dated market observations, with source information and limitations.</p></article><article><h3>Connect</h3><p>Marketplace listings, buyer inquiries, saved favourites, messaging and notifications.</p></article></div>
    </section>
    <section className="landing-section landing-journeys" aria-label="Your workspace">
      <article id="farmers"><div className="landing-journey-art landing-journey-art--farmer" role="group" aria-label="Illustrative farmer workflow"><span>Field boundaries</span><span>Crop cycles</span><span>Intelligence history</span><span>Publish produce</span></div><h2>Your land, in perspective.</h2><p>Map land → Maintain records → Explore intelligence → Discover markets → Publish produce.</p><Link className="terrain-action terrain-action--sprout" to="/register">Join as a farmer</Link></article>
      <article id="buyers"><div className="landing-journey-art landing-journey-art--buyer" role="group" aria-label="Illustrative buyer workflow"><div><strong>Produce discovery</strong><span>Filter by crop and location</span></div><div><strong>Compare and save</strong><span>Review listing details</span></div><div><strong>Connect</strong><span>Send an inquiry</span></div></div><h2>Find the right harvest.</h2><p>Discover produce → Compare listings → Save favourites → Contact farmers.</p><Link className="terrain-action terrain-action--outline" to="/marketplace">Browse produce</Link><Link className="landing-text-link" to="/register">Create a buyer account</Link></article>
    </section>
    <section className="landing-section landing-evidence" id="evidence"><div className="landing-section-heading"><h2>Built around evidence.</h2></div><ul className="landing-feature-list"><li>Source-backed agricultural information</li><li>Transparent model limitations</li><li>Dated market observations</li><li>Explainable model attention</li></ul><div id="privacy"><h3>Privacy and data use</h3><p>Public product illustrations contain no account records or real field coordinates. Field maps may use OpenStreetMap with attribution and the workspace privacy notice. Only use information you are authorized to provide. <Link to="/privacy">Read our privacy policy.</Link></p></div></section>
    <section className="landing-closing"><h2>Bring your agricultural decisions together.</h2><div className="terrain-hero-actions"><Link to="/register" className="terrain-action terrain-action--sprout">Get started with KrishiNect</Link><Link to="/login" className="terrain-action terrain-action--outline">Open your workspace</Link></div></section>
    <footer className="landing-footer"><div><BrandLogo to="/" variant="dark"/><p>Rooted in nature. Driven by intelligence.</p></div><div><h3>Platform</h3>{links.map(([label, href]) => <a key={href} href={href}>{label}</a>)}<Link to="/marketplace">Marketplace</Link></div><div><h3>Intelligence</h3>{modules.map(([name], index) => <a href={'#module-' + (index + 1)} key={name}>{name}</a>)}</div><div><h3>Resources</h3><Link to="/register">Create an account</Link><Link to="/login">Sign in</Link><a href="#evidence">Responsible use</a><Link to="/privacy">Privacy policy</Link></div><p className="landing-copyright">© 2026 KrishiNect.</p></footer>
  </main>;
}
