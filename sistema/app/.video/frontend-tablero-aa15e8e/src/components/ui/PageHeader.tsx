import { Fragment, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import {
  Breadcrumb, BreadcrumbItem, BreadcrumbLink, BreadcrumbList, BreadcrumbPage, BreadcrumbSeparator,
} from './shadcn/breadcrumb';

export interface Miga {
  label: string;
  /** Sin `to` es la página actual. */
  to?: string;
}

interface PageHeaderProps {
  title: string;
  description?: ReactNode;
  /** Camino desde el inicio del rol (Nielsen N6, Mandel 2: dónde estoy y cómo vuelvo). */
  breadcrumbs?: Miga[];
  /** Vuelta explícita en las vistas de detalle. */
  volver?: { to: string; label: string };
  actions?: ReactNode;
  tag?: ReactNode;
}

/** Encabezado único de página: migas, título (h1), descripción, vuelta y acciones principales. */
export function PageHeader({ title, description, breadcrumbs, volver, actions, tag }: PageHeaderProps) {
  return (
    <header className="mb-6 flex flex-col gap-3">
      {breadcrumbs && breadcrumbs.length > 0 && (
        <Breadcrumb>
          <BreadcrumbList>
            {breadcrumbs.map((miga, i) => (
              <Fragment key={`${miga.label}-${i}`}>
                {i > 0 && <BreadcrumbSeparator />}
                <BreadcrumbItem>
                  {miga.to ? (
                    <BreadcrumbLink asChild><Link to={miga.to}>{miga.label}</Link></BreadcrumbLink>
                  ) : (
                    <BreadcrumbPage>{miga.label}</BreadcrumbPage>
                  )}
                </BreadcrumbItem>
              </Fragment>
            ))}
          </BreadcrumbList>
        </Breadcrumb>
      )}
      {volver && (
        <Link to={volver.to} className="inline-flex w-fit items-center gap-1.5 text-sm font-medium text-primary hover:underline">
          <ArrowLeft className="size-4" aria-hidden="true" /> {volver.label}
        </Link>
      )}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 flex-col gap-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="m-0 text-2xl font-semibold tracking-tight text-foreground">{title}</h1>
            {tag}
          </div>
          {description && <p className="m-0 max-w-3xl text-sm text-muted-foreground">{description}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
    </header>
  );
}
