import { act, fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import Knowledge from './Knowledge';

const mocks = vi.hoisted(() => ({ search: vi.fn(), resources: vi.fn(), resource: vi.fn() }));
vi.mock('../../services/adminService', () => ({ knowledgeService: mocks }));
vi.mock('../../services/api', () => ({ getErrorMessage: () => 'Knowledge service unavailable' }));

const scheme = { id: '1', source_key: 'scheme-kcc-v1', title: 'Kisan Credit Card', publisher: 'DFS', licence: 'Official source summary', url: 'https://example.gov.in', region: 'India', crop: null, category: 'government-scheme', published_on: null, verified_on: '2026-12-28', content_sha256: 'abc' };

function renderPath(path: string) {
  return render(<MemoryRouter initialEntries={[path]}><Routes><Route path="/knowledge" element={<Knowledge/>}/><Route path="/knowledge/:sourceKey" element={<Knowledge/>}/></Routes></MemoryRouter>);
}

describe('Knowledge Hub catalogue', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    mocks.resources.mockResolvedValue({ items: [scheme], total: 1, page: 1, page_size: 100, pages: 1 });
  });

  it('browses categorized resources and opens official-source detail', async () => {
    mocks.resource.mockResolvedValue({ ...scheme, text: '# Kisan Credit Card\n\nThis is a loan facility.' });
    renderPath('/knowledge');
    expect(await screen.findByRole('heading', { name: 'Kisan Credit Card' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('link', { name: 'Read details' }));
    expect(await screen.findByText('This is a loan facility.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open official source' })).toHaveAttribute('href', 'https://example.gov.in');
    expect(screen.getByText(/does not determine eligibility/i)).toBeInTheDocument();
  });

  it('filters the catalogue by category and searches with that category', async () => {
    mocks.search.mockResolvedValue({ corpus_documents: 1, sufficient_evidence: false, passages: [] });
    renderPath('/knowledge');
    fireEvent.change(await screen.findByLabelText('Category'), { target: { value: 'government-scheme' } });
    expect(mocks.resources).toHaveBeenCalledWith('government-scheme');
    fireEvent.change(screen.getByLabelText('Search resources'), { target: { value: 'credit card' } });
    fireEvent.submit(screen.getByRole('search'));
    expect(await screen.findByText(/No matching approved source/)).toBeInTheDocument();
    expect(mocks.search).toHaveBeenCalledWith('credit card', '', 'government-scheme');
  });

  it('ignores a search response after the category changes', async () => {
    let resolveSearch!: (value: unknown) => void;
    mocks.search.mockImplementation(() => new Promise(resolve => { resolveSearch = resolve; }));
    renderPath('/knowledge');
    await screen.findByRole('heading', { name: 'Kisan Credit Card' });
    fireEvent.change(screen.getByLabelText('Search resources'), { target: { value: 'credit card' } });
    fireEvent.submit(screen.getByRole('search'));
    fireEvent.change(screen.getByLabelText('Category'), { target: { value: 'government-scheme' } });
    await act(async () => resolveSearch({ corpus_documents: 1, sufficient_evidence: false, passages: [] }));
    expect(screen.queryByText(/No matching approved source/)).not.toBeInTheDocument();
  });
});
