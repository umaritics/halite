/** Normalize GET /maintenance/assets responses (page object or legacy array). */

export function unwrapAssetsPage(data) {
  if (Array.isArray(data)) {
    return { items: data, total: data.length, limit: data.length, offset: 0 };
  }
  return {
    items: Array.isArray(data?.items) ? data.items : [],
    total: Number(data?.total) || 0,
    limit: data?.limit ?? null,
    offset: Number(data?.offset) || 0,
  };
}
