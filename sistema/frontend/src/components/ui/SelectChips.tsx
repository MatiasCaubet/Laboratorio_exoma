import { forwardRef, useState, useId, useImperativeHandle } from 'react';
import { Chip } from './Chip';

export interface SelectChipOption {
  value: string | number;
  label: string;
  disabled?: boolean;
}

interface SelectChipsProps {
  label?: string;
  error?: string;
  helperText?: string;
  options: SelectChipOption[];
  value: (string | number)[];
  onChange: (value: (string | number)[]) => void;
  required?: boolean;
  disabled?: boolean;
  maxHeight?: string; // ej: '200px'
}

interface SelectChipsRef {
  focus: () => void;
}

export const SelectChips = forwardRef<SelectChipsRef, SelectChipsProps>(
  ({ label, error, helperText, options, value, onChange, required, disabled, maxHeight = '200px' }, ref) => {
    const generatedId = useId();
    const labelId = `${generatedId}-label`;
    const errorId = `${generatedId}-error`;
    const helperId = `${generatedId}-helper`;
    const listboxId = `${generatedId}-listbox`;
    const [focusedIndex, setFocusedIndex] = useState(-1);

    const handleChipClick = (optionValue: string | number) => {
      if (disabled) return;
      const opt = options.find(o => o.value === optionValue);
      if (opt?.disabled) return;
      const newValue = value.includes(optionValue)
        ? value.filter(v => v !== optionValue)
        : [...value, optionValue];
      onChange(newValue);
    };

    const handleKeyDown = (e: React.KeyboardEvent, optionValue: string | number, index: number) => {
      if (disabled) return;
      const opt = options.find(o => o.value === optionValue);
      if (opt?.disabled) return;
      
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        handleChipClick(optionValue);
      } else if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
        e.preventDefault();
        const nextIndex = (index + 1) % options.length;
        const nextOpt = options[nextIndex];
        if (!nextOpt?.disabled) {
          setFocusedIndex(nextIndex);
        }
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
        e.preventDefault();
        const prevIndex = (index - 1 + options.length) % options.length;
        const prevOpt = options[prevIndex];
        if (!prevOpt?.disabled) {
          setFocusedIndex(prevIndex);
        }
      } else if (e.key === 'Home') {
        e.preventDefault();
        setFocusedIndex(0);
      } else if (e.key === 'End') {
        e.preventDefault();
        setFocusedIndex(options.length - 1);
      }
    };

    useImperativeHandle(ref, () => ({
      focus: () => {
        const firstChip = document.getElementById(`${listboxId}-chip-0`);
        firstChip?.focus();
      }
    }));

    const isSelected = (optionValue: string | number) => value.includes(optionValue);
    const describedBy = [error ? errorId : null, helperText ? helperId : null].filter(Boolean).join(' ') || undefined;

    return (
      <div className="form-group" style={{ width: '100%' }}>
        {label && (
          <label id={labelId} className="lbl" htmlFor={listboxId}>
            {label}
            {required && <span style={{ color: 'var(--color-danger-text)', marginLeft: '4px' }}>*</span>}
          </label>
        )}
        <div
          id={listboxId}
          role="listbox"
          aria-multiselectable="true"
          aria-labelledby={labelId}
          aria-describedby={describedBy}
          aria-invalid={error ? 'true' : 'false'}
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '8px',
            padding: '8px',
            border: `1px solid ${error ? 'var(--color-danger-text)' : 'var(--color-input-border)'}`,
            borderRadius: 'var(--radius-md)',
            background: 'var(--color-input-bg)',
            minHeight: '48px',
            maxHeight,
            overflowY: 'auto',
            transition: 'border-color var(--transition-fast), box-shadow var(--transition-fast)',
          }}
          onFocus={() => {}}
          onBlur={() => {}}
          tabIndex={disabled ? -1 : 0}
          onKeyDown={(e) => {
            if (e.key === 'Tab') return;
            const enabledOptions = options.filter(o => !o.disabled);
            const currentOption = enabledOptions[focusedIndex];
            if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
              e.preventDefault();
              const nextIndex = enabledOptions.indexOf(currentOption) + 1;
              const nextEnabled = enabledOptions[nextIndex % enabledOptions.length];
              if (nextEnabled) setFocusedIndex(options.indexOf(nextEnabled));
            } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
              e.preventDefault();
              const prevIndex = enabledOptions.indexOf(currentOption) - 1;
              const prevEnabled = enabledOptions[prevIndex >= 0 ? prevIndex : enabledOptions.length - 1];
              if (prevEnabled) setFocusedIndex(options.indexOf(prevEnabled));
            } else if (e.key === 'Home') {
              e.preventDefault();
              const firstEnabled = enabledOptions[0];
              if (firstEnabled) setFocusedIndex(options.indexOf(firstEnabled));
            } else if (e.key === 'End') {
              e.preventDefault();
              const lastEnabled = enabledOptions[enabledOptions.length - 1];
              if (lastEnabled) setFocusedIndex(options.indexOf(lastEnabled));
            }
          }}
        >
          {options.map((option, index) => (
            <Chip
              key={String(option.value)}
              id={`${listboxId}-chip-${index}`}
              role="option"
              aria-selected={isSelected(option.value)}
              aria-disabled={option.disabled || disabled}
              tabIndex={disabled ? -1 : (focusedIndex === index ? 0 : -1)}
              onClick={() => handleChipClick(option.value)}
              onKeyDown={(e) => handleKeyDown(e, option.value, index)}
              style={{
                background: isSelected(option.value)
                  ? 'var(--color-primary)'
                  : option.disabled || disabled
                    ? 'var(--color-tag-muted-bg)'
                    : 'var(--color-chip-bg)',
                color: isSelected(option.value)
                  ? 'white'
                  : option.disabled || disabled
                    ? 'var(--color-tag-muted-text)'
                    : 'var(--color-chip-text)',
                borderColor: isSelected(option.value)
                  ? 'var(--color-primary)'
                  : option.disabled || disabled
                    ? 'var(--color-tag-muted-border)'
                    : 'transparent',
                cursor: option.disabled || disabled ? 'not-allowed' : 'pointer',
                opacity: option.disabled || disabled ? 0.6 : 1,
                transition: 'all 150ms ease',
                borderWidth: isSelected(option.value) ? '2px' : '1px',
                borderStyle: 'solid',
              }}
            >
              {option.label}
              {isSelected(option.value) && (
                <span style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  width: '16px',
                  height: '16px',
                  marginLeft: '6px',
                  borderRadius: '50%',
                  background: 'var(--color-card-bg)',
                  color: 'var(--color-primary)',
                  fontSize: 'var(--text-xs)',
                  fontWeight: 'bold',
                  lineHeight: 1,
                }}>
                  ✓
                </span>
              )}
            </Chip>
          ))}
          {options.length === 0 && (
            <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)', padding: '4px 8px' }}>
              Sin opciones disponibles
            </span>
          )}
        </div>
        {error && (
          <p id={errorId} style={{ color: 'var(--color-danger-text)', fontSize: 'var(--text-xs)', marginTop: '4px' }}>
            {error}
          </p>
        )}
        {helperText && !error && (
          <p id={helperId} style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', marginTop: '4px' }}>
            {helperText}
          </p>
        )}
      </div>
    );
  }
);

SelectChips.displayName = 'SelectChips';