import type { HTMLAttributes } from 'react';

interface TagProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: 'api' | 'bd' | 'out' | 'src' | 'pend' | 'default' | 'urgent' | 'muted';
}

export function Tag({ children, variant = 'default', className = '', style, ...props }: TagProps) {
  const variantClasses = {
    api: 'tag api',
    bd: 'tag bd',
    out: 'tag out',
    src: 'tag src',
    pend: 'tag pend',
    default: 'tag',
    urgent: 'tag urgent',
    muted: 'tag muted',
  };

  return (
    <span className={`${variantClasses[variant]} ${className}`.trim()} style={style} {...props}>
      {children}
    </span>
  );
}