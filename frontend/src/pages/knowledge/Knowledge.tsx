import React, { FormEvent, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { EmptyState, ErrorNotice, Loading } from '../../components/common/States';
import { knowledgeService } from '../../services/adminService';
import { getErrorMessage } from '../../services/api';
import type { KnowledgeDocument, KnowledgeResource, KnowledgeSearchResult } from '../../types/platform';
import { formatDate } from '../../utils/format';
import './Knowledge.css';

export default function Knowledge(): React.ReactElement {
  const { sourceKey } = useParams<{ sourceKey: string }>();
  const [query, setQuery] = useState('');
  const [crop, setCrop] = useState('');
  const [category, setCategory] = useState('');
  const [categoryOptions, setCategoryOptions] = useState<string[]>([]);
  const [resources, setResources] = useState<KnowledgeDocument[]>([]);
  const [resource, setResource] = useState<KnowledgeResource | null>(null);
  const [result, setResult] = useState<KnowledgeSearchResult | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const searchGeneration = useRef(0);

  useEffect(() => {
    let active = true;
    knowledgeService.resources().then(data => {
      if (!active) return;
      setCategoryOptions([...new Set(data.items.map(item => item.category))].sort());
    }).catch(err => { if (active) setError(getErrorMessage(err)); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true); setError('');
    if (sourceKey) {
      knowledgeService.resource(sourceKey).then(data => { if (active) setResource(data); })
        .catch(err => { if (active) { setResource(null); setError(getErrorMessage(err)); } })
        .finally(() => { if (active) setLoading(false); });
    } else {
      setResource(null);
      knowledgeService.resources(category || undefined).then(data => { if (active) setResources(data.items); })
        .catch(err => { if (active) setError(getErrorMessage(err)); })
        .finally(() => { if (active) setLoading(false); });
    }
    return () => { active = false; };
  }, [sourceKey, category]);

  async function search(event: FormEvent) {
    event.preventDefault();
    const generation = ++searchGeneration.current;
    setLoading(true); setError(''); setResult(null);
    try {
      const found = await knowledgeService.search(query.trim(), crop.trim(), category || undefined);
      if (generation === searchGeneration.current) setResult(found);
    } catch (err) { if (generation === searchGeneration.current) setError(getErrorMessage(err)); }
    finally { if (generation === searchGeneration.current) setLoading(false); }
  }

  if (sourceKey) return <section className="page platform-page terrain-knowledge">
    <Link to="/knowledge" className="text-button">← All resources</Link>
    {loading && <Loading what="resource" />}
    {error && <ErrorNotice message={error} />}
    {resource && <article className="panel knowledge-detail">
      <p className="eyebrow">{resource.category.replace(/-/g, ' ')}</p>
      <h1>{resource.title}</h1>
      <p className="meta-text">{resource.publisher} · {resource.region ?? 'Geographic scope not specified'}{resource.crop ? ` · ${resource.crop}` : ''}{resource.published_on ? ` · Published ${formatDate(resource.published_on)}` : ''}</p>
      <div className="knowledge-body">{resource.text.split(/\n\s*\n/).map((block, index) => {
        const value = block.trim();
        if (!value) return null;
        if (value.startsWith('### ')) return <h3 key={index}>{value.slice(4)}</h3>;
        if (value.startsWith('## ')) return <h2 key={index}>{value.slice(3)}</h2>;
        if (value.startsWith('# ')) return <h2 key={index}>{value.slice(2)}</h2>;
        return <p key={index}>{value.replace(/^[-*] /gm, '• ')}</p>;
      })}</div>
      <div className="knowledge-source">
        {resource.url?.startsWith('https://') && <a href={resource.url} target="_blank" rel="noreferrer noopener">Open official source</a>}
        <p>{resource.licence} · Verified {resource.verified_on ? formatDate(resource.verified_on) : 'date not recorded'}</p>
      </div>
      {resource.category === 'government-scheme' && <p className="notice">KrishiNect is not a government service and does not determine eligibility. Check the official source and the current state, crop, and application window before acting.</p>}
    </article>}
  </section>;

  return <section className="page platform-page terrain-knowledge knowledge-library">
    <header className="page-header"><div><p className="eyebrow">Reference library</p><h1>Agricultural Knowledge Hub</h1>
      <p className="page-subtitle">Practical summaries and official scheme references, with source and verification details.</p></div></header>
    {error && <ErrorNotice message={error} />}
    <form className="panel knowledge-search" role="search" onSubmit={search}>
      <div className="knowledge-search-field knowledge-search-query">
        <label htmlFor="knowledge-query">Search resources</label>
        <input id="knowledge-query" type="search" value={query} minLength={2} maxLength={200} required onChange={event => setQuery(event.target.value)} />
      </div>
      <div className="knowledge-search-field">
        <label htmlFor="knowledge-category">Category</label>
        <select id="knowledge-category" value={category} onChange={event => { searchGeneration.current++; setResult(null); setCategory(event.target.value); }}><option value="">All categories</option>{categoryOptions.map(value => <option key={value} value={value}>{value.replace(/-/g, ' ')}</option>)}</select>
      </div>
      <div className="knowledge-search-field">
        <label htmlFor="knowledge-crop">Crop (optional)</label>
        <input id="knowledge-crop" value={crop} maxLength={128} onChange={event => setCrop(event.target.value)} placeholder="e.g. tomato" />
      </div>
      <div className="knowledge-search-actions"><button type="submit" disabled={loading || query.trim().length < 2}>Search</button></div>
    </form>

    {loading && <Loading what="resources" />}
    {result && !result.sufficient_evidence && <section className="panel"><EmptyState title={result.corpus_documents === 0 ? 'No documents have been added yet' : 'Not enough evidence'}><p>No matching approved source supports this search. Try different terms or ask a local agriculture officer.</p></EmptyState></section>}
    {result?.passages.map((passage, index) => <article className="panel" key={`${passage.document_title}-${index}`}>
      <h2>{passage.section ?? passage.document_title}</h2><blockquote>{passage.excerpt}</blockquote>
      <p className="meta-text">{passage.document_title} · {passage.publisher} · {passage.licence}{passage.verified_on ? ` · Verified ${formatDate(passage.verified_on)}` : ''}</p>
      <Link to={`/knowledge/${encodeURIComponent(passage.source_key)}`} className="secondary-button">Open resource</Link>
    </article>)}

    {!result && !loading && (resources.length === 0 ? <section className="panel"><EmptyState title="No resources in this category yet"><p>Approved references will appear here after an administrator reviews and indexes them.</p></EmptyState></section> : <section className="knowledge-grid" aria-label="Knowledge resources">
      {resources.map(item => <article className="panel knowledge-card" key={item.source_key}>
        <p className="eyebrow">{item.category.replace(/-/g, ' ')}</p><h2>{item.title}</h2>
        <p>{item.publisher} · {item.region ?? 'Scope not specified'}</p>
        {item.verified_on && <p className="meta-text">Source checked {formatDate(item.verified_on)}</p>}
        <Link to={`/knowledge/${encodeURIComponent(item.source_key)}`} className="secondary-button">Read details</Link>
      </article>)}
    </section>)}
    <p className="meta-text">Guidance is general unless its source states otherwise. Confirm crop and local recommendations with your KVK or agriculture department. Scheme eligibility and application windows must be checked with the official authority.</p>
  </section>;
}
