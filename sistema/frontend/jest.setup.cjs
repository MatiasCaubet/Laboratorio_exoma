// Jest setup file - runs before each test suite
// Polyfill TextEncoder/TextDecoder for jsdom (needed by react-router)
if (typeof global.TextEncoder === 'undefined') {
  const { TextEncoder, TextDecoder } = require('util');
  global.TextEncoder = TextEncoder;
  global.TextDecoder = TextDecoder;
}

// Define CSS variables used by Alert component (GenomIT palette)
const style = document.createElement('style');
style.textContent = `
  :root {
    --color-info-bg: #dbeafe;
    --color-info-border: #3b82f6;
    --color-info-text: #1e40af;
    --color-warn-bg: #fef3c7;
    --color-warn-border: #f59e0b;
    --color-warn-text: #92400e;
    --color-danger-bg: #fee2e2;
    --color-danger-border: #ef4444;
    --color-danger-text: #991b1b;
    --color-success-bg: #dcfce7;
    --color-success-border: #22c55e;
    --color-success-text: #166534;
  }
`;
document.head.appendChild(style);