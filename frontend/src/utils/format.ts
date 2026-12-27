const SQ_M_PER_HECTARE = 10_000;
const SQ_M_PER_ACRE = 4046.8564224;

function number(value: number, digits: number): string {
  return value.toLocaleString('en-IN', { maximumFractionDigits: digits });
}

/** Area in the three units farmers commonly use. */
export function formatArea(squareMetres: number | null, hectares: number | null = null): string {
  const metres = squareMetres ?? (hectares === null ? null : hectares * SQ_M_PER_HECTARE);
  if (metres === null) return 'Area not recorded';
  return `${number(metres / SQ_M_PER_HECTARE, 3)} ha · ${number(metres / SQ_M_PER_ACRE, 3)} acres · ${number(metres, 0)} m²`;
}

export function formatDate(value: string): string {
  const date = value.length === 10 ? new Date(`${value}T12:00:00`) : new Date(value);
  return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
}

export function formatDateTime(value: string): string {
  return new Date(value).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
}

export function label(value: string): string {
  const text = value.replace(/[_.]/g, ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export function today(): string {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10);
}
