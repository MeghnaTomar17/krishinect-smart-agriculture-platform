/**
 * KrishiNect - context/UserContext.tsx
 *
 * Purpose: User profile provider
 * Responsibilities: React context
 * Future Dependencies: authService
 * TODO: Provide state to tree
 */


import React, { createContext, useContext } from 'react';

const Ctx = createContext<unknown>(null);

export function UserProvider({ children }: React.PropsWithChildren): React.ReactElement {
  return <Ctx.Provider value={null}>{children}</Ctx.Provider>;
}

export function useUserContext() {
  return useContext(Ctx);
}
