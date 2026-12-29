import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { PriceChart } from './PriceChart';

describe('Observed price chart', () => {
  it('does not connect dates across missing reporting intervals', () => {
    const { container } = render(<PriceChart points={[{date:'2024-01-01',price:100},{date:'2024-01-08',price:110},{date:'2024-01-22',price:120}]} unit="INR/quintal" intervalDays={7} label="Observed prices" />);
    expect(screen.getByRole('img', { name:'Observed prices' })).toBeInTheDocument();
    expect(container.querySelectorAll('line[stroke="currentColor"]')).toHaveLength(1);
    expect(container.querySelectorAll('circle')).toHaveLength(3);
  });
  it('keeps a single observation visible and does not invent a trend', () => {
    const {container} = render(<PriceChart points={[{date:'2024-01-01',price:2500}]} unit="INR/quintal" intervalDays={7} label="Observed prices" />);
    expect(container.querySelectorAll('circle')).toHaveLength(1);
    expect(container.querySelectorAll('line[stroke="currentColor"]')).toHaveLength(0);
  });
});
