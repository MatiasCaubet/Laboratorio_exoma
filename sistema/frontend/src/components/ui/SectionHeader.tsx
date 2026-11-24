import type { ReactNode } from 'react';

interface SectionHeaderProps {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  tag?: ReactNode;
  className?: string;
}

export function SectionHeader({ title, subtitle, actions, tag, className = '' }: SectionHeaderProps) {
  return (
    <div className={`section-header ${className}`.trim()}>
      <div className="stack-sm" style={{ gap: 'var(--space-xs)' }}>
        <h2 className="sec">{title}</h2>
        {subtitle && <p className="text-muted" style={{ margin: 0 }}>{subtitle}</p>}
      </div>
      {(tag || actions) && (
        <div className="cluster-md">
          {tag}
          {actions}
        </div>
      )}
    </div>
  );
}
