// VITE_API_BASE_URL should include the API prefix, e.g. https://api.example.com/api/v1.
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

/** Convert backend-relative uploaded image paths to the API host in split deployments. */
export function resolveBackendAsset(url) {
  if (!url || !url.startsWith('/uploads/')) return url;
  if (API_BASE_URL.startsWith('/')) return url;
  try {
    const backendOrigin = new URL(API_BASE_URL).origin;
    return `${backendOrigin}${url}`;
  } catch {
    return url;
  }
}
