/**
 * KrishiNect - main.tsx
 *
 * Purpose: React entry point
 * Responsibilities: Mount App to DOM
 * Future Dependencies: App.tsx
 * TODO: Global CSS
 */


import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';
import './product.css';
import './living-terrain.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
