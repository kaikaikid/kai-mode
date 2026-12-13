import React from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';
import App from './App';

const host = document.getElementById('root');
if (!host) throw new Error('#root 缺失');
createRoot(host).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
