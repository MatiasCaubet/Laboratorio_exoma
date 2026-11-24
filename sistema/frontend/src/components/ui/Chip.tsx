import type { HTMLAttributes } from 'react';

interface ChipProps extends HTMLAttributes<HTMLSpanElement> {
  onRemove?: () => void;
  removable?: boolean;
}

export function Chip({ children, className = '', onRemove, removable = false, style, ...props }: ChipProps) {
  return (
    <span className={`chip ${className}`.trim()} style={style} {...props}>
      {children}
      {removable && onRemove && (
        <button
          type="button"
          onClick={onRemove}
          style={{
            background: 'none',
            border: 'none',
            cursor: 'pointer',
            padding: '0 4px',
            fontSize: 'var(--text-lg)',
            lineHeight: 1,
            color: 'inherit',
            opacity: 0.7,
          }}
          aria-label="Eliminar"
        >
          ×
        </button>
      )}
    </span>
  );
}