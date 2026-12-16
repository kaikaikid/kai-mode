import React from 'react';
import {createRoot} from 'react-dom/client';
import {Theme} from '@astryxdesign/core/theme';
import {kaiTheme} from './theme.js';
import './global.css';
import {Shell} from './shell';

createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <Theme theme={kaiTheme}>
      <Shell />
    </Theme>
  </React.StrictMode>,
);
