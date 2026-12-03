// In-memory, user-scoped read cache and in-flight request deduplicator.
// Never persists authenticated clinical/maintenance payloads to Web Storage.

const MAX_CACHE_ENTRIES = 64;
const cache = new Map();
const inFlight = new Map();

export function userScopeKey(user) {
  if (!user) return 'anon';
  return `${user.id || 'anon'}:${user.organization_id || 'none'}:${user.role || 'none'}`;
}

function compositeKey(scope, key) {
  return `${scope}::${key}`;
}

export function getCached(scope, key, maxAgeMs) {
  const fullKey = compositeKey(scope, key);
  const entry = cache.get(fullKey);
  if (!entry) return { hit: false, value: undefined };
  if (typeof maxAgeMs === 'number' && Date.now() - entry.updatedAt > maxAgeMs) {
    cache.delete(fullKey);
    return { hit: false, value: undefined };
  }
  return { hit: true, value: entry.value };
}

export function setCached(scope, key, value) {
  const fullKey = compositeKey(scope, key);
  if (!cache.has(fullKey) && cache.size >= MAX_CACHE_ENTRIES) {
    const oldest = cache.keys().next().value;
    if (oldest !== undefined) cache.delete(oldest);
  }
  cache.set(fullKey, { value, updatedAt: Date.now() });
}

export function deleteCached(scope, key) {
  cache.delete(compositeKey(scope, key));
}

export function invalidateScopePrefix(scope, prefix = '') {
  const target = compositeKey(scope, prefix);
  for (const key of cache.keys()) {
    if (key.startsWith(target)) {
      cache.delete(key);
    }
  }
}

export function clearQueryCache() {
  cache.clear();
  inFlight.clear();
}

export function dedupeInFlight(scope, key, fetcher) {
  const fullKey = compositeKey(scope, key);
  const existing = inFlight.get(fullKey);
  if (existing) return existing;
  const promise = Promise.resolve()
    .then(fetcher)
    .finally(() => {
      if (inFlight.get(fullKey) === promise) {
        inFlight.delete(fullKey);
      }
    });
  inFlight.set(fullKey, promise);
  return promise;
}
