/**
 * KrishiNect - context/AuthContext.tsx
 *
 * Purpose: Auth provider
 * Responsibilities: React context
 * Future Dependencies: useAuth
 * TODO: Provide state to tree
 */


import React, { createContext, useContext } from 'react';

const Ctx = createContext<unknown>(null);

export function AuthProvider({ children }: React.PropsWithChildren): React.ReactElement {
  return <Ctx.Provider value={null}>{children}</Ctx.Provider>;
}

export function useAuthContext() {
  return useContext(Ctx);
}
