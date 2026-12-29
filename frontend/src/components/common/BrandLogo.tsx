import { Link } from 'react-router-dom';

type BrandVariant = 'light' | 'dark' | 'mono';
type BrandSize = 'sm' | 'md' | 'lg';

/** One original local mark and the Living Terrain editorial wordmark. */
export default function BrandLogo({ to, onClick, variant = 'light', size = 'md', symbolOnly = false }: {
  to?: string; onClick?: () => void; variant?: BrandVariant; size?: BrandSize; symbolOnly?: boolean;
}) {
  const suffix = variant === 'light' ? '' : `-${variant}`;
  const className = `terrain-brand brand-logo brand-logo--${variant} brand-logo--${size}`;
  const content = <><img className="brand-logo-symbol" src={`/brand/symbol${suffix}.svg`} width="36" height="36" alt="" aria-hidden="true" />{!symbolOnly && <span className="brand-logo-wordmark">KrishiNect</span>}</>;
  if (to !== undefined) return <Link to={to} onClick={onClick} className={className} aria-label="KrishiNect home">{content}</Link>;
  return <span className={className} role="img" aria-label="KrishiNect">{content}</span>;
}
