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
    <div className={`section-header ${className}`}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
        <h2 className="sec">{title}</h2>
        {subtitle && <p style={{ margin: 0, fontSize: '14px', color: '#4A5563' }}>{subtitle}</p>}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
        {tag}
        {actions}
      </div>
    </div>
  );
}