if (process.env.VERCEL === '1') {
  const apiBase = process.env.VITE_API_BASE_URL?.trim();
  if (!apiBase) {
    throw new Error('Set VITE_API_BASE_URL in Vercel to the backend API base, ending in /api/v1.');
  }
  let parsed;
  try {
    parsed = new URL(apiBase);
  } catch {
    throw new Error('VITE_API_BASE_URL must be an absolute HTTPS URL, for example https://api.example.com/api/v1.');
  }
  if (parsed.protocol !== 'https:' || !parsed.pathname.replace(/\/$/, '').endsWith('/api/v1')) {
    throw new Error('VITE_API_BASE_URL must use HTTPS and end in /api/v1.');
  }
}
