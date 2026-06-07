#!/usr/bin/env python3
"""Generate KrishiNect frontend scaffold files."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend" / "src"

TS_HEADER = """/**
 * KrishiNect - {path}
 *
 * Purpose: {purpose}
 * Responsibilities: {resp}
 * Future Dependencies: {deps}
 * TODO: {todo}
 */

"""


def w(rel: str, content: str) -> None:
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text(content, encoding="utf-8")
        print("created", rel)


# package.json
w(
    "frontend/package.json",
    """{
  "name": "krishinect-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview",
    "lint": "eslint . --ext ts,tsx --report-unused-disable-directives --max-warnings 0"
  },
  "dependencies": {
    "axios": "^1.6.0",
    "leaflet": "^1.9.4",
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-leaflet": "^4.2.1",
    "react-router-dom": "^6.21.0"
  },
  "devDependencies": {
    "@types/leaflet": "^1.9.8",
    "@types/react": "^18.2.0",
    "@types/react-dom": "^18.2.0",
    "@vitejs/plugin-react": "^4.2.0",
    "typescript": "^5.3.0",
    "vite": "^5.0.0"
  }
}
""",
)

w(
    "frontend/tsconfig.json",
    """{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "baseUrl": ".",
    "paths": { "@/*": ["src/*"] }
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
""",
)

w(
    "frontend/tsconfig.node.json",
    '{"compilerOptions":{"composite":true,"skipLibCheck":true,"module":"ESNext","moduleResolution":"bundler","allowSyntheticDefaultImports":true},"include":["vite.config.ts"]}',
)

w(
    "frontend/vite.config.ts",
    TS_HEADER.format(
        path="vite.config.ts",
        purpose="Vite bundler configuration",
        resp="Dev server, aliases, React plugin",
        deps="main.tsx",
        todo="Proxy /api to backend in dev",
    )
    + """import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
  server: {
    port: 5173,
    // TODO: proxy: { '/api': 'http://localhost:8000' }
  },
});
""",
)

w(
    "frontend/index.html",
    """<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>KrishiNect</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
""",
)

w(
    "frontend/Dockerfile",
    """# KrishiNect Frontend - multi-stage build (scaffold)
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
""",
)

w("frontend/public/.gitkeep", "")

pages = [
    ("pages/auth/Login.tsx", "Farmer/buyer login page", "AuthLayout, authService"),
    ("pages/auth/Register.tsx", "Registration page", "AuthLayout, authService"),
    ("pages/dashboard/FarmerDashboard.tsx", "Farmer dashboard shell", "DashboardLayout, cropService"),
    ("pages/dashboard/BuyerDashboard.tsx", "Buyer dashboard shell", "DashboardLayout"),
    ("pages/marketplace/CropListings.tsx", "Browse listings", "marketplace components"),
    ("pages/marketplace/CropDetails.tsx", "Listing detail", "cropService"),
    ("pages/marketplace/CreateListing.tsx", "Create listing form", "cropService"),
    ("pages/mandi/MandiPrices.tsx", "Mandi price search UI", "mandiService, useMandi"),
    ("pages/maps/FarmMap.tsx", "Leaflet farm map", "mapService, useMap"),
    ("pages/profile/Profile.tsx", "Profile management", "authService"),
    ("pages/messages/Chat.tsx", "Messaging UI", "messageService"),
    ("pages/analytics/Analytics.tsx", "Phase 2 analytics placeholder", "none"),
]

for rel, purpose, deps in pages:
    name = Path(rel).stem
    w(
        f"frontend/src/{rel}",
        TS_HEADER.format(path=rel, purpose=purpose, resp=f"Render {name} UI shell", deps=deps, todo="Implement UI and API wiring in Phase 1")
        + f"""
import React from 'react';

/** Placeholder page – no business logic */
export default function {name}(): React.ReactElement {{
  return (
    <div className="krishinect-page krishinect-{name.lower()}">
      <h1>{name}</h1>
      <p>TODO: Phase 1 – implement {purpose.lower()}</p>
    </div>
  );
}}
""",
    )

components = [
    ("components/common/Button.tsx", "Button", "common"),
    ("components/common/Card.tsx", "Card", "common"),
    ("components/forms/FormField.tsx", "FormField", "forms"),
    ("components/maps/MapContainer.tsx", "MapContainer", "maps"),
    ("components/charts/PriceChart.tsx", "PriceChart", "charts"),
    ("components/marketplace/ListingCard.tsx", "ListingCard", "marketplace"),
    ("components/dashboard/StatCard.tsx", "StatCard", "dashboard"),
]

for rel, name, _ in components:
    w(
        f"frontend/src/{rel}",
        TS_HEADER.format(path=rel, purpose=f"Reusable {name} component", resp="UI primitive shell", deps="pages", todo="Style and props in Phase 1")
        + f"""
import React from 'react';

export function {name}(props: React.PropsWithChildren): React.ReactElement {{
  return <div className="krishinect-{name.lower()}">{{props.children}}</div>;
}}
""",
    )

hooks = [
    ("hooks/useAuth.ts", "Auth state hook", "AuthContext, authService"),
    ("hooks/useMap.ts", "Map data hook", "mapService"),
    ("hooks/useMandi.ts", "Mandi prices hook", "mandiService"),
]
for rel, purpose, deps in hooks:
    name = Path(rel).stem
    w(
        f"frontend/src/{rel}",
        TS_HEADER.format(path=rel, purpose=purpose, resp="Encapsulate client state", deps=deps, todo="Wire to API")
        + f"""
export function {name}() {{
  // TODO: implement
  return {{ loading: false, error: null, data: null }};
}}
""",
    )

services = [
    ("services/api.ts", "Axios instance", "VITE_API_URL"),
    ("services/authService.ts", "Auth API calls", "api.ts"),
    ("services/cropService.ts", "Crop listing API", "api.ts"),
    ("services/mandiService.ts", "Mandi API", "api.ts"),
    ("services/mapService.ts", "GIS API", "api.ts"),
    ("services/messageService.ts", "Messages API", "api.ts"),
]
for rel, purpose, deps in services:
    name = Path(rel).stem
    w(
        f"frontend/src/{rel}",
        TS_HEADER.format(path=rel, purpose=purpose, resp="HTTP client methods", deps=deps, todo="Add typed methods")
        + f"""
// TODO: import axios from 'axios';
export const {name} = {{
  notImplemented: async () => {{ throw new Error('Phase 1: implement {name}'); }},
}};
""",
    )

contexts = [
    ("context/AuthContext.tsx", "Auth provider", "useAuth"),
    ("context/UserContext.tsx", "User profile provider", "authService"),
]
for rel, purpose, deps in contexts:
    name = Path(rel).stem.replace("Context", "")
    w(
        f"frontend/src/{rel}",
        TS_HEADER.format(path=rel, purpose=purpose, resp="React context", deps=deps, todo="Provide state to tree")
        + f"""
import React, {{ createContext, useContext }} from 'react';

const Ctx = createContext<unknown>(null);

export function {name}Provider({{ children }}: React.PropsWithChildren): React.ReactElement {{
  return <Ctx.Provider value={{null}}>{{children}}</Ctx.Provider>;
}}

export function use{name}Context() {{
  return useContext(Ctx);
}}
""",
    )

layouts = [
    ("layouts/AuthLayout.tsx", "Auth pages layout"),
    ("layouts/DashboardLayout.tsx", "Dashboard shell with nav"),
]
for rel, purpose in layouts:
    name = Path(rel).stem
    w(
        f"frontend/src/{rel}",
        TS_HEADER.format(path=rel, purpose=purpose, resp="Layout wrapper", deps="react-router", todo="Add navigation")
        + f"""
import React from 'react';
import {{ Outlet }} from 'react-router-dom';

export default function {name}(): React.ReactElement {{
  return (
    <div className="layout-{name.lower()}">
      <header>KrishiNect</header>
      <main><Outlet /></main>
    </div>
  );
}}
""",
    )

w(
    "frontend/src/routes/AppRoutes.tsx",
    TS_HEADER.format(path="routes/AppRoutes.tsx", purpose="Application route tree", resp="Define all routes", deps="pages, layouts", todo="Lazy load pages")
    + """
import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import AuthLayout from '../layouts/AuthLayout';
import DashboardLayout from '../layouts/DashboardLayout';
import Login from '../pages/auth/Login';
import Register from '../pages/auth/Register';
import FarmerDashboard from '../pages/dashboard/FarmerDashboard';
import BuyerDashboard from '../pages/dashboard/BuyerDashboard';
import CropListings from '../pages/marketplace/CropListings';
import CropDetails from '../pages/marketplace/CropDetails';
import CreateListing from '../pages/marketplace/CreateListing';
import MandiPrices from '../pages/mandi/MandiPrices';
import FarmMap from '../pages/maps/FarmMap';
import Profile from '../pages/profile/Profile';
import Chat from '../pages/messages/Chat';
import Analytics from '../pages/analytics/Analytics';

export default function AppRoutes(): React.ReactElement {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>
        <Route element={<DashboardLayout />}>
          <Route path="/farmer" element={<FarmerDashboard />} />
          <Route path="/buyer" element={<BuyerDashboard />} />
          <Route path="/marketplace" element={<CropListings />} />
          <Route path="/marketplace/:id" element={<CropDetails />} />
          <Route path="/marketplace/create" element={<CreateListing />} />
          <Route path="/mandi" element={<MandiPrices />} />
          <Route path="/maps" element={<FarmMap />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/messages" element={<Chat />} />
          <Route path="/analytics" element={<Analytics />} />
        </Route>
        <Route path="/" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
""",
)

w(
    "frontend/src/routes/ProtectedRoutes.tsx",
    TS_HEADER.format(path="routes/ProtectedRoutes.tsx", purpose="Auth guard wrapper", resp="Redirect unauthenticated users", deps="AuthContext", todo="Check JWT")
    + """
import React from 'react';
import { Navigate } from 'react-router-dom';

export function ProtectedRoute({ children }: React.PropsWithChildren): React.ReactElement {
  const isAuthenticated = false; // TODO: read from AuthContext
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}
""",
)

types_files = {
    "types/user.ts": "export type UserRole = 'farmer' | 'buyer' | 'admin';\n\nexport interface User {\n  id: string;\n  email: string;\n  role: UserRole;\n}\n",
    "types/crop.ts": "export interface CropListing {\n  id: string;\n  title: string;\n  pricePerUnit: number;\n  quantity: number;\n  unit: string;\n}\n",
    "types/mandi.ts": "export interface MandiPrice {\n  crop: string;\n  state: string;\n  priceModal?: number;\n  priceDate: string;\n}\n",
}
for rel, body in types_files.items():
    w(f"frontend/src/{rel}", TS_HEADER.format(path=rel, purpose="Domain types", resp="TypeScript interfaces", deps="services", todo="Sync with OpenAPI") + body)

w(
    "frontend/src/utils/constants.ts",
    TS_HEADER.format(path="utils/constants.ts", purpose="App constants", resp="API URLs, roles", deps="none", todo="Use import.meta.env")
    + "export const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';\n",
)

w(
    "frontend/src/utils/helpers.ts",
    TS_HEADER.format(path="utils/helpers.ts", purpose="Formatting helpers", resp="Display utilities", deps="none", todo="Add date/currency formatters")
    + "export function placeholderHelper(): void {\n  // TODO\n}\n",
)

w(
    "frontend/src/App.tsx",
    TS_HEADER.format(path="App.tsx", purpose="Root component", resp="Compose providers and routes", deps="AppRoutes", todo="Wrap AuthProvider")
    + """
import React from 'react';
import AppRoutes from './routes/AppRoutes';

export default function App(): React.ReactElement {
  return <AppRoutes />;
}
""",
)

w(
    "frontend/src/main.tsx",
    TS_HEADER.format(path="main.tsx", purpose="React entry point", resp="Mount App to DOM", deps="App.tsx", todo="Global CSS")
    + """
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
""",
)

w("frontend/src/vite-env.d.ts", '/// <reference types="vite/client" />\n')
w("frontend/src/assets/images/.gitkeep", "")
w("frontend/src/assets/icons/.gitkeep", "")
w("frontend/src/assets/logos/.gitkeep", "")

print("Frontend scaffold complete.")
