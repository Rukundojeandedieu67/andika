export const apiBaseUrl =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "/api/v1"

export function apiOrigin(): string {
  return new URL(apiBaseUrl, window.location.origin).origin
}
