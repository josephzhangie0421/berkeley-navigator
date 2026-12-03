// The local two-server demo uses port 8000; hosted pages use their own origin.
const localDemo = ['localhost', '127.0.0.1'].includes(window.location.hostname)
  && window.location.port === '8080';
export const API_BASE_URL = localDemo ? 'http://localhost:8000' : '';
