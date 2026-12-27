import React, { FormEvent, useState } from 'react';
import { EmptyState, ErrorNotice, Loading } from '../../components/common/States';
import { getErrorMessage } from '../../services/api';
import { knowledgeService } from '../../services/adminService';
import type { KnowledgeSearchResult } from '../../types/platform';
import { formatDate } from '../../utils/format';

export default function Knowledge(): React.ReactElement {
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<KnowledgeSearchResult | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const search = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError('');
    setResult(null);
    try {
      setResult(await knowledgeService.search(query.trim()));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="page platform-page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Reference library</p>
          <h1>Knowledge search</h1>
          <p className="page-subtitle">Passages from approved documents, shown with their source. This is a search, not generated advice.</p>
        </div>
      </header>
      <form className="panel toolbar" role="search" onSubmit={search}>
        <label htmlFor="knowledge-query">Search</label>
        <input id="knowledge-query" type="search" value={query} minLength={2} maxLength={200} required onChange={(event) => setQuery(event.target.value)} />
        <button type="submit" disabled={loading || query.trim().length < 2}>Search</button>
      </form>
      {error && <ErrorNotice message={error} />}
      {loading && <Loading what="results" />}
      {result && !result.sufficient_evidence && (
        <section className="panel">
          <EmptyState title={result.corpus_documents === 0 ? 'No documents have been added yet' : 'Not enough evidence'}>
            <p>{result.corpus_documents === 0 ? 'An administrator needs to add approved documents before search can answer.' : 'No approved document covers this search. Try other words, or ask a local agriculture officer.'}</p>
          </EmptyState>
        </section>
      )}
      {result?.passages.map((passage, index) => (
        <article className="panel" key={index}>
          <h2>{passage.section ?? passage.document_title}</h2>
          <blockquote>{passage.excerpt}</blockquote>
          <p className="meta-text">
            {passage.url ? <a href={passage.url} target="_blank" rel="noreferrer noopener">{passage.document_title}</a> : passage.document_title}
            {' · '}{passage.publisher}{passage.published_on ? ` · ${formatDate(passage.published_on)}` : ''} · {passage.licence}
          </p>
        </article>
      ))}
    </section>
  );
}
