import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

const cache = new Map<string, { at: number; data: unknown }>();
const TTL = 60_000;

/** GET a JSON endpoint with loading/error state and a small in-memory cache. Pass null to skip. */
export function useApi<T>(path: string | null) {
  const cached = path ? (cache.get(path)?.data as T | undefined) : undefined;
  const [data, setData] = useState<T | undefined>(cached);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(!!path && cached === undefined);
  const seq = useRef(0);

  const load = useCallback(
    async (force = false) => {
      if (!path) return;
      const hit = cache.get(path);
      if (!force && hit && Date.now() - hit.at < TTL) {
        setData(hit.data as T);
        setLoading(false);
        setError(null);
        return;
      }
      const id = ++seq.current;
      setLoading(true);
      setError(null);
      try {
        const d = await api<T>(path);
        if (id !== seq.current) return;
        cache.set(path, { at: Date.now(), data: d });
        setData(d);
      } catch (e) {
        if (id === seq.current) setError((e as Error).message);
      } finally {
        if (id === seq.current) setLoading(false);
      }
    },
    [path],
  );

  useEffect(() => {
    load();
  }, [load]);

  return { data, error, loading, reload: () => load(true) };
}

export function useDebounced<T>(value: T, ms = 300) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}
