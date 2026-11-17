import { useState } from 'react';
import { Card, Tag, StatePill, Button, Table } from '@/components/ui';

interface EstudioDisponible {
  prioridad: string;
  estudio: string;
  patologias: string;
  genes: number;
  hallazgos: string;
  datos: string;
  estado: string;
  urgente: boolean;
}

interface EstudioAsignado {
  id: string;
  patologias: string;
  tomado: string;
  estado: string;
  action: string;
}

const mockDisponibles: EstudioDisponible[] = [
  { prioridad: 'Pompe urgente', estudio: 'EST-0008', patologias: 'Pompe', genes: 4, hallazgos: 'No', datos: '10/03 · ACTG', estado: 'Datos crudos recibidos', urgente: true },
  { prioridad: '1', estudio: 'EST-0005', patologias: 'Fabry', genes: 7, hallazgos: 'Sí', datos: '09/03 · ACTG', estado: 'Datos crudos recibidos', urgente: false },
  { prioridad: '2', estudio: 'EST-0014', patologias: 'Gaucher', genes: 5, hallazgos: 'No', datos: '08/03 · ACTG', estado: 'Datos crudos recibidos', urgente: false },
  { prioridad: '3', estudio: 'EST-0015', patologias: 'Mucopolisacaridosis I, ASMD', genes: 9, hallazgos: 'No', datos: '07/03 · ACTG', estado: 'Datos crudos recibidos', urgente: false },
];

const mockMisEstudios: EstudioAsignado[] = [
  { id: 'EST-0006', patologias: 'Pompe', tomado: '05/03/2024', estado: 'En análisis', action: 'Registrar variantes' },
];

const columnasDisponibles = [
  {
    key: 'prioridad',
    header: 'Prioridad',
    render: (item: EstudioDisponible) =>
      item.urgente ? (
        <StatePill variant="urgent">Pompe urgente</StatePill>
      ) : (
        <span>{item.prioridad}</span>
      ),
  },
  { key: 'estudio', header: 'Estudio' },
  { key: 'patologias', header: 'Patologías' },
  { key: 'genes', header: 'Genes' },
  { key: 'hallazgos', header: 'Hallazgos secundarios' },
  { key: 'datos', header: 'Datos crudos' },
  {
    key: 'estado',
    header: 'Estado',
    render: () => <StatePill variant="default">Datos crudos recibidos</StatePill>,
  },
  {
    key: 'actions',
    header: 'Acción',
    render: () => <Button variant="primary" type="button">Tomar estudio</Button>,
  },
];

export function Bandeja() {
  const [activeTab, setActiveTab] = useState<'disponibles' | 'mis-estudios'>('disponibles');

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Estudios disponibles para análisis</h1>
        <p className="page-subtitle">Estudios con datos crudos recibidos desde la Facility de secuenciación, todavía sin bioinformático asignado. Orden de llegada; Pompe urgente con prioridad.</p>
      </div>

      <Card style={{ background: '#FFFFFF', border: '1px solid var(--color-border)' }}>
        <div style={{ display: 'flex', gap: '10px', alignItems: 'center', fontSize: '14px' }}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#0F5F63" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
            <path d="M13.7 21a2 2 0 0 1-3.4 0" />
          </svg>
          Aviso: hay 2 estudios nuevos con datos crudos recibidos.
        </div>
        <Tag variant="out">1 · Aviso a todos los bioinformáticos</Tag>
      </Card>

      <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
        <button
          className={`btn ${activeTab === 'disponibles' ? 'btn-primary' : ''}`}
          onClick={() => setActiveTab('disponibles')}
          style={{ minHeight: '44px' }}
        >
          Estudios disponibles
        </button>
        <button
          className={`btn ${activeTab === 'mis-estudios' ? 'btn-primary' : ''}`}
          onClick={() => setActiveTab('mis-estudios')}
          style={{ minHeight: '44px' }}
        >
          Mis estudios en análisis
        </button>
      </div>

      {activeTab === 'disponibles' && (
        <Card style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '8px', padding: '16px 20px' }}>
            <h2 className="sec">Cola de estudios</h2>
            <Tag variant="bd">2 · BD: estudios en Datos crudos recibidos</Tag>
          </div>
          <Table<EstudioDisponible>
            columns={columnasDisponibles}
            data={mockDisponibles}
            keyExtractor={(item) => item.estudio}
            emptyMessage="No hay estudios disponibles"
            striped={false}
          />
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center', padding: '12px 20px', fontSize: '13px', color: '#4A5563' }}>
            <Tag variant="bd">3 · BD: asigna bioinformático</Tag> Al tomarlo, el estudio pasa a En análisis de un bioinformático y sale de la cola de los demás.
          </div>
        </Card>
      )}

      {activeTab === 'mis-estudios' && (
        <Card>
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '8px', padding: '16px 20px', borderBottom: '1px solid var(--color-divider)' }}>
            <h2 className="sec">Mis estudios en análisis</h2>
            <Tag variant="bd">4 · BD: estudios asignados</Tag>
          </div>
          <div style={{ padding: '8px 0', borderBottom: '1px solid var(--color-divider)' }}>
            {mockMisEstudios.map((estudio) => (
              <div key={estudio.id} style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: '8px', fontSize: '14px' }}>
                <span>{estudio.id} · {estudio.patologias} · tomado {estudio.tomado}</span>
                <span>
                  <StatePill variant="default">{estudio.estado}</StatePill> ·{' '}
                  <a href="/bioinformatico/variantes/EST-0006" style={{ color: '#0F5F63' }}>{estudio.action}</a>
                </span>
              </div>
            ))}
          </div>
        </Card>
      )}

      <div style={{ padding: '12px', borderRadius: '8px', background: '#FFFFFF', border: '1px solid var(--color-border)', fontSize: '12px', lineHeight: 1.5, color: '#2B3440', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <span style={{ fontWeight: 600, fontSize: '11px', letterSpacing: '.06em', textTransform: 'uppercase', color: '#4A5563' }}>Flujo de datos</span>
        <span><Tag variant="out">1</Tag> Cuando llegan datos crudos se avisa a todos los bioinformáticos. Canal y lista de avisos: P-12.</span>
        <span><Tag variant="bd">2</Tag> Lectura de estudios en Datos crudos recibidos desde la Facility de secuenciación, con Pompe urgente primero.</span>
        <span><Tag variant="bd">3</Tag> Escritura de la asignación y cambio a En análisis de un bioinformático. Recibir datos crudos no equivale a tomar el estudio.</span>
        <span><Tag variant="bd">4</Tag> Lectura de los estudios asignados a este bioinformático.</span>
        <span><Tag variant="pend">P-12</Tag> Lista de avisos internos: pendiente.</span>
      </div>
    </div>
  );
}