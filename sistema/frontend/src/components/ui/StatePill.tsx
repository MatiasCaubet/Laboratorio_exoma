import type { HTMLAttributes } from 'react';

interface StatePillProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'muted' | 'success' | 'urgent';
}

export function StatePill({ children, variant = 'default', className = '', style, ...props }: StatePillProps) {
  const variantClasses = {
    default: 'st',
    muted: 'st muted',
    success: 'st success',
    urgent: 'st urgent',
  };

  return (
    <span className={`${variantClasses[variant]} ${className}`.trim()} style={style} {...props}>
      {children}
    </span>
  );
}