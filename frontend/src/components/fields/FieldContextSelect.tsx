import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { fieldService } from '../../services/fieldService';
import type { Field } from '../../types/field';

/** Optional field a prediction is saved against. The form works without one. */
export function FieldContextSelect({ value, onChange, disabled }: { value: string; onChange: (fieldId: string) => void; disabled: boolean }): React.ReactElement {
  const [fields, setFields] = useState<Field[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    fieldService.listFields({ page_size: 100 })
      .then((page) => { if (active) setFields(page.items); })
      .catch(() => { if (active) setFailed(true); });
    return () => { active = false; };
  }, []);

  if (failed) return <p className="meta-text">Your fields could not be loaded. You can still run a prediction.</p>;
  if (fields && fields.length === 0) {
    return <p className="meta-text"><Link to="/maps">Draw a field</Link> to keep predictions in its history.</p>;
  }
  return (
    <label className="field-context">
      Save to field (optional)
      <select value={value} disabled={disabled || !fields} onChange={(event) => onChange(event.target.value)}>
        <option value="">No field</option>
        {fields?.map((field) => <option key={field.id} value={field.id}>{field.name}</option>)}
      </select>
    </label>
  );
}

export function SavedNotice({ fieldId, recordId, historyStatus }: { fieldId: string; recordId?: string; historyStatus?: string }): React.ReactElement | null {
  if (!recordId || historyStatus === "not_saved") return <p className="notice" role="status">{historyStatus === "not_saved" ? "Prediction completed, but was not saved to history." : "Prediction completed, but saving to history could not be confirmed."}</p>;
  return (
    <p className="form-success" role="status">
      Saved to your prediction history.{' '}
      {fieldId && <Link to={`/fields/${fieldId}`}>Open field</Link>}
    </p>
  );
}
