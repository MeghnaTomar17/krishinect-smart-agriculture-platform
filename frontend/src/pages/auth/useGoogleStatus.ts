import { useEffect, useState } from 'react';
import { authService, type GoogleStatus } from '../../services/authService';

/** Feature discovery is optional; a failed request never blocks password sign-in. */
export function useGoogleStatus(active: boolean, accountId?: string): GoogleStatus | null {
  const [result, setResult] = useState<{ accountId?: string; status: GoogleStatus | null } | null>(null);
  useEffect(() => {
    if (!active) return;
    let current = true;
    void (async () => {
      try {
        const result = await authService.googleStatus();
        if (current) setResult({ accountId, status: result });
      } catch {
        if (current) setResult({ accountId, status: null });
      }
    })();
    return () => { current = false; };
  }, [active, accountId]);
  return active && result && result.accountId === accountId ? result.status : null;
}
