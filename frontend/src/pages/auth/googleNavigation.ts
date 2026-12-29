/** Do not turn a backend response into an unrestricted browser redirect. */
export function googleAuthorizationUrl(value: string): string {
  const url = new URL(value);
  if (url.origin !== 'https://accounts.google.com' || url.username || url.password || url.pathname !== '/o/oauth2/v2/auth') {
    throw new Error('Unexpected Google authorization endpoint');
  }
  return url.href;
}

export function navigateToGoogle(value: string): void {
  window.location.assign(googleAuthorizationUrl(value));
}
