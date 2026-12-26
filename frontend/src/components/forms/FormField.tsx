import React from 'react';

export interface FormFieldProps {
  label: string;
  children: React.ReactElement<Record<string, unknown>>;
  hint?: string;
  error?: string;
  id?: string;
  required?: boolean;
}

export function FormField({ label, children, hint, error, id: suppliedId, required }: FormFieldProps): React.ReactElement {
  const generatedId = React.useId();
  const id = suppliedId ?? `field-${generatedId.replace(/:/g, '')}`;
  const fieldId = typeof children.props.id === 'string' ? children.props.id : id;
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const describedBy = [
    typeof children.props['aria-describedby'] === 'string' ? children.props['aria-describedby'] : '',
    hint ? hintId : '',
    error ? errorId : '',
  ].filter(Boolean).join(' ');
  const field = React.cloneElement(children, {
    id: fieldId,
    'aria-invalid': error ? true : children.props['aria-invalid'],
    'aria-describedby': describedBy || undefined,
    'aria-required': required ? true : children.props['aria-required'],
    required: required ? true : children.props.required,
  });

  return (
    <div className="krishinect-formfield">
      <label htmlFor={fieldId}>{label}{required && <span aria-hidden="true"> *</span>}</label>
      {field}
      {hint && <span className="field-hint" id={hintId}>{hint}</span>}
      {error && <span className="field-error" id={errorId} role="alert">{error}</span>}
    </div>
  );
}
