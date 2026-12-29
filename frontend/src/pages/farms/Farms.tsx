import React, { FormEvent, useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { EmptyState, ErrorNotice, Loading, Pager } from '../../components/common/States';
import { getErrorMessage } from '../../services/api';
import { fieldService } from '../../services/fieldService';
import type { Farm, Field } from '../../types/field';
import type { PaginatedResponse } from '../../types/marketplace';
import { formatArea } from '../../utils/format';

export default function Farms(): React.ReactElement {
  const [farms, setFarms] = useState<Farm[]>([]);
  const [fields, setFields] = useState<PaginatedResponse<Field> | null>(null);
  const [farmId, setFarmId] = useState('');
  const [page, setPage] = useState(1);
  const [showArchived, setShowArchived] = useState(false);
  const [name, setName] = useState('');
  const [locality, setLocality] = useState('');
  const [editing, setEditing] = useState<Farm | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [farmPage, fieldPage] = await Promise.all([
        fieldService.listFarms(showArchived),
        fieldService.listFields({ page, page_size: 12, farm_id: farmId || undefined, include_archived: showArchived }),
      ]);
      setFarms(farmPage.items);
      setFields(fieldPage);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [farmId, page, showArchived]);

  useEffect(() => { void load(); }, [load]);

  const resetForm = () => { setEditing(null); setName(''); setLocality(''); };

  const run = async (action: () => Promise<unknown>) => {
    setBusy(true);
    setError('');
    try {
      await action();
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const saveFarm = (event: FormEvent) => {
    event.preventDefault();
    const payload = { name: name.trim(), locality: locality.trim() || null };
    void run(async () => {
      if (editing) await fieldService.updateFarm(editing.id, payload);
      else await fieldService.createFarm(payload);
      resetForm();
    });
  };

  const archiveFarm = (farm: Farm) => {
    if (!farm.archived_at && !window.confirm(`Archive ${farm.name}? Its history is kept and you can restore it.`)) return;
    void run(() => fieldService.setFarmArchived(farm.id, !farm.archived_at));
  };

  const farmName = (id: string | null) => farms.find((farm) => farm.id === id)?.name;

  return (
    <section className="page platform-page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Your land</p>
          <h1>Farms and fields</h1>
          <p className="page-subtitle">A farm groups your fields. Each field keeps its own crops, soil readings and predictions.</p>
        </div>
        <Link className="button-link" to="/maps">Draw a field</Link>
      </header>

      {error && <ErrorNotice message={error} onRetry={() => void load()} />}

      <div className="split-layout">
        <section className="panel" aria-labelledby="fields-heading">
          <div className="panel-heading">
            <h2 id="fields-heading">Fields{fields ? ` (${fields.total})` : ''}</h2>
            <div className="toolbar aligned-filter-toolbar">
              <div className="filter-field">
                <label htmlFor="field-farm-filter">Farm</label>
                <select id="field-farm-filter" value={farmId} onChange={(event) => { setPage(1); setFarmId(event.target.value); }}>
                  <option value="">All farms</option>
                  {farms.map((farm) => <option key={farm.id} value={farm.id}>{farm.name}</option>)}
                </select>
              </div>
              <label className="inline-check">
                <input type="checkbox" checked={showArchived} onChange={(event) => { setPage(1); setShowArchived(event.target.checked); }} />
                Show archived
              </label>
            </div>
          </div>
          {loading ? <Loading what="your fields" /> : !fields ? null : fields.items.length === 0 ? (
            <EmptyState title="No fields yet">
              <p>Draw a field boundary on the map to record crops and keep predictions against it.</p>
              <Link to="/maps">Draw your first field</Link>
            </EmptyState>
          ) : (
            <ul className="record-list">
              {fields.items.map((field) => (
                <li key={field.id}>
                  <div>
                    <Link to={`/fields/${field.id}`}><strong>{field.name}</strong></Link>
                    <span className="meta-text">{formatArea(field.area_sq_m, field.area_hectares)}</span>
                    <span className="meta-text">{farmName(field.farm_id) ?? 'Not assigned to a farm'}</span>
                  </div>
                  {field.archived_at && <span className="chip">Archived</span>}
                </li>
              ))}
            </ul>
          )}
          {fields && <Pager page={fields.page} pages={fields.pages} onPage={setPage} label="Field pages" />}
        </section>

        <aside className="panel" aria-labelledby="farms-heading">
          <h2 id="farms-heading">Farms</h2>
          <form className="stack-form" onSubmit={saveFarm}>
            <label>Farm name<input value={name} maxLength={255} required onChange={(event) => setName(event.target.value)} /></label>
            <label>Village or locality<input value={locality} maxLength={255} onChange={(event) => setLocality(event.target.value)} /></label>
            <div className="action-row">
              <button type="submit" disabled={busy || !name.trim()}>{editing ? 'Save farm' : 'Add farm'}</button>
              {editing && <button type="button" className="secondary-button" onClick={resetForm}>Cancel</button>}
            </div>
          </form>
          {farms.length === 0 ? <p className="meta-text">No farms yet. A field can also be saved without one.</p> : (
            <ul className="record-list">
              {farms.map((farm) => (
                <li key={farm.id}>
                  <div>
                    <strong>{farm.name}</strong>
                    <span className="meta-text">{farm.locality ?? 'No locality'} · {farm.field_count} field{farm.field_count === 1 ? '' : 's'}</span>
                  </div>
                  <div className="row-actions">
                    {!farm.archived_at && (
                      <button type="button" className="secondary-button" aria-label={`Edit ${farm.name}`} onClick={() => { setEditing(farm); setName(farm.name); setLocality(farm.locality ?? ''); }}>Edit</button>
                    )}
                    <button type="button" className="secondary-button" disabled={busy} aria-label={`${farm.archived_at ? 'Restore' : 'Archive'} ${farm.name}`} onClick={() => archiveFarm(farm)}>
                      {farm.archived_at ? 'Restore' : 'Archive'}
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </aside>
      </div>
    </section>
  );
}
