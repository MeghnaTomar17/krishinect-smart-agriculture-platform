import { Link } from 'react-router-dom';
import BrandLogo from '../components/common/BrandLogo';
import './PrivacyPolicy.css';

export default function PrivacyPolicy() {
  return (
    <div className="privacy-page">
      <header className="privacy-header">
        <BrandLogo to="/" variant="dark" />
        <Link to="/">Back to KrishiNect</Link>
      </header>
      <main id="privacy-content" className="privacy-content">
        <h1>Privacy policy</h1>
        <p className="privacy-date">Last updated: 29 December 2026</p>
        <p>KrishiNect is a student-built, non-commercial portfolio and educational project for agricultural decision support. This policy explains how the application handles information when you use its public pages or create a workspace.</p>

        <section>
          <h2>Information you provide</h2>
          <ul>
            <li><strong>Account:</strong> your email, display name, farmer or buyer role, and optional phone number, district, state or organization. Passwords for email/password accounts are stored as hashes, not plain text.</li>
            <li><strong>Workspace:</strong> farm and field records, boundaries or locations you enter, crop cycles, soil readings, agricultural observations and supported intelligence inputs and results.</li>
            <li><strong>Marketplace:</strong> listing descriptions, produce details, prices, quantities, uploaded listing images, optionally published locality or coordinates, favourites, inquiries and messages.</li>
          </ul>
          <p>When you choose to use your device location, your browser requests permission. You can decline and enter coordinates manually. Only submit information and images you are authorized to share.</p>
        </section>

        <section>
          <h2>Authentication and Google Sign-In</h2>
          <p>Email/password sign-in uses session cookies and short-lived access tokens. Cookies support session restoration and protection against unwanted cross-site requests, and authentication records and rate limits help prevent misuse.</p>
          <p>If Google Sign-In is enabled and you choose it, Google handles authentication. KrishiNect requests basic OpenID, email and profile scopes and uses your Google account identifier, verified email and display name to create or link your account and sign you in. We do not request access to Gmail, Drive, contacts or other Google account content, and do not receive your Google password. Google identity is used for authentication and account setup, not advertising or model training. See <a href="https://policies.google.com/privacy">Google's privacy policy</a>.</p>
        </section>

        <section>
          <h2>How information is used and shared</h2>
          <p>Information supports your workspace, field management, agricultural estimates, marketplace interactions, notifications, account security, moderation and troubleshooting. Published listings, seller display names, stated district/state, listing images and any chosen public location may be visible to visitors. Inquiries and messages are available to the participating accounts; private farm and prediction records are subject to authenticated access controls. The project maintainer may access stored information as necessary for operation, troubleshooting or security.</p>
          <p>Prediction requests are processed by KrishiNect's configured model services. Successful predictions may be saved with their inputs, results and linked field. Plant disease images are relayed for inference rather than saved in prediction history; the history can contain image dimensions, format, optional location and classification results. The application does not use your submissions to retrain its models. It does not sell personal information or use advertising trackers.</p>
        </section>

        <section>
          <h2>External services</h2>
          <ul>
            <li><strong>Maps:</strong> opening an interactive map requests tiles from <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>. Tile requests can reveal the viewed area and your network address to the provider. See its <a href="https://osmfoundation.org/wiki/Privacy_Policy">privacy policy</a>.</li>
            <li><strong>Weather:</strong> when configured, <a href="https://open-meteo.com/">Open-Meteo</a> receives the requested field coordinates to return weather information.</li>
            <li><strong>Email:</strong> the configured SMTP email provider processes recipient addresses and transactional messages for verification and password recovery when enabled.</li>
            <li><strong>Market and knowledge sources:</strong> public AGMARKNET/data.gov.in data and approved knowledge resources provide dated observations and cited agricultural information. Source links lead to external websites; government and dataset attribution remains with the relevant material.</li>
            <li><strong>Infrastructure:</strong> the hosting service and existing Leaflet stylesheet CDN (unpkg) may receive ordinary connection or request information, such as IP address and timestamps. External providers have their own policies.</li>
          </ul>
        </section>

        <section>
          <h2>Storage, security and your choices</h2>
          <p>Account and workspace information is stored in the application's database or configured upload storage. Session tokens expire and can be revoked; application and infrastructure logs may be retained for security and troubleshooting. We retain records as needed to operate the project and maintain associated records and backups; there is no automatic account-deletion or fixed retention schedule implemented at present.</p>
          <p>You can manage profile information, listings and sessions using available workspace controls, sign out, choose not to provide optional details, or decline location permission. You may request access, correction or deletion of your information by contacting the project maintainer. Do not enter sensitive or confidential records into this educational demonstration.</p>
        </section>

        <section>
          <h2>Contact and updates</h2>
          <p>For privacy questions or data requests, contact the maintainer through the <a href="https://github.com/MeghnaTomar17/krishinect-smart-agriculture-platform">KrishiNect project repository</a>. Ask for a private contact channel before sharing account details; never post passwords, tokens or private records in a public issue. Changes to this policy will be reflected on this page with an updated date.</p>
        </section>
        <Link className="privacy-back" to="/">Return to KrishiNect</Link>
      </main>
    </div>
  );
}
