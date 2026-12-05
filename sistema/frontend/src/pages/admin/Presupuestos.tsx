// Presupuestos y decisiones de obra social (Administrativo). Corrige el registro de la decisión (antes se enviaba el
// resultado anterior), muestra datos reales en la tabla (sin «N/A» ni «Admin» fijos), calcula los genes adicionales
// desde el estudio y confirma las acciones que no se pueden deshacer (Nielsen N1, N2, N5; Mandel 2).
import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import {
  Alert, Button, Card, Checkbox, Combobox, Input, Modal, PageHeader, SectionHeader, Skeleton, Table, Tag, useConfirmar,
} from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { listarEstudiosAdministrativo } from '@/services/estudios';
import { avisarExito } from '@/lib/toast';
import { codigoEstudio, fecha, moneda } from '@/lib/formato';
import { soloDigitos } from '@/lib/validaciones';
import type { Autorizacion, EstudioListOut } from '@/types';

const BASE_USD = 500;
const GEN_EXTRA_USD = 30;
const GENES_INCLUIDOS = 5;

export function Presupuestos() {
  const { emitirPresupuesto, listarObrasSociales, registrarAutorizacion, listarAutorizaciones, loading, error } = useGestionEconomica();
  const confirmar = useConfirmar();

  const [pendientes, setPendientes] = useState<EstudioListOut[] | null>(null);
  const [autorizaciones, setAutorizaciones] = useState<Autorizacion[]>([]);
  const [obrasSociales, setObrasSociales] = useState<Array<{ id: string; nombre: string }>>([]);
  const [elegido, setElegido] = useState<EstudioListOut | null>(null);
  const [genesAdicionales, setGenesAdicionales] = useState(0);
  const [hallazgos, setHallazgos] = useState(false);
  const [estudioDecision, setEstudioDecision] = useState('');
  const [obraSocialDecision, setObraSocialDecision] = useState('');
  const [registrando, setRegistrando] = useState<'Autorizada' | 'Rechazada' | null>(null);

  const cargarDatos = useCallback(async () => {
    const [res, auths, os] = await Promise.all([
      listarEstudiosAdministrativo({ estado: 'Creado' }).catch(() => null),
      listarAutorizaciones(),
      listarObrasSociales(),
    ]);
    setPendientes(res ? res.items : []);
    if (auths) setAutorizaciones(auths);
    if (os) setObrasSociales(os.items.map((o) => ({ id: o.id, nombre: o.nombre })));
  }, [listarAutorizaciones, listarObrasSociales]);

  useEffect(() => {
    void Promise.all([
      listarEstudiosAdministrativo({ estado: 'Creado' }).catch(() => null),
      listarAutorizaciones(),
      listarObrasSociales(),
    ]).then(([res, auths, os]) => {
      setPendientes(res ? res.items : []);
      if (auths) setAutorizaciones(auths);
      if (os) setObrasSociales(os.items.map((o) => ({ id: o.id, nombre: o.nombre })));
    });
  }, [listarAutorizaciones, listarObrasSociales]);

  const nombreObraSocial = useMemo(() => {
    const porId = new Map(obrasSociales.map((o) => [String(o.id), o.nombre]));
    return (id: number | null) => (id === null ? '—' : porId.get(String(id)) ?? 'Obra social registrada');
  }, [obrasSociales]);

  const abrirEmitir = (estudio: EstudioListOut) => {
    setElegido(estudio);
    // ESC-57: USD 500 hasta 5 genes y USD 30 por cada gen que exceda los 5. El listado solo cuenta los genes
    // obligatorios (no los adicionales que agregó el médico), así que el valor es un punto de partida a revisar.
    setGenesAdicionales(Math.max(0, (estudio.genes ?? 0) - GENES_INCLUIDOS));
    setHallazgos(estudio.hallazgos?.toLowerCase().startsWith('s') ?? false);
  };

  const total = BASE_USD + genesAdicionales * GEN_EXTRA_USD;

  const emitir = async (e: FormEvent) => {
    e.preventDefault();
    if (!elegido) return;
    const ok = await confirmar({
      titulo: `¿Emitir el presupuesto de ${codigoEstudio(elegido.id)}?`,
      descripcion: `Total: ${moneda(total, 'USD')}. El paciente ${elegido.paciente} lo va a ver para elegir cómo pagar.`,
      confirmar: 'Emitir presupuesto',
    });
    if (!ok) return;
    const resultado = await emitirPresupuesto({
      id_estudio: elegido.id,
      cantidad_genes_adicionales: genesAdicionales,
      hallazgos_secundarios: hallazgos,
    });
    if (resultado) {
      avisarExito('Presupuesto emitido', `${codigoEstudio(elegido.id)} · ${moneda(total, 'USD')}`);
      setElegido(null);
      await cargarDatos();
    }
  };

  const registrarDecision = async (resultado: 'Autorizada' | 'Rechazada') => {
    const estudio = pendientes?.find((p) => String(p.id) === estudioDecision);
    const os = obrasSociales.find((o) => String(o.id) === obraSocialDecision);
    if (!estudio || !os) return;
    const ok = await confirmar({
      titulo: `¿Registrar la cobertura como ${resultado.toLowerCase()}?`,
      descripcion: `${codigoEstudio(estudio.id)} · ${estudio.paciente} · ${os.nombre}. La decisión queda registrada y no se puede cambiar desde acá.`,
      confirmar: `Registrar ${resultado.toLowerCase()}`,
      peligro: resultado === 'Rechazada',
    });
    if (!ok) return;
    setRegistrando(resultado);
    try {
      // El resultado se pasa directo: antes se leía del estado y podía enviarse la decisión anterior.
      const r = await registrarAutorizacion({ id_estudio: estudio.id, id_obra_social: parseInt(os.id, 10), resultado });
      if (r) {
        avisarExito(`Cobertura ${resultado.toLowerCase()} registrada`, `${codigoEstudio(estudio.id)} · ${estudio.paciente}`);
        setEstudioDecision('');
        setObraSocialDecision('');
        await cargarDatos();
      }
    } finally {
      setRegistrando(null);
    }
  };

  const puedeDecidir = Boolean(estudioDecision && obraSocialDecision) && registrando === null;

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="Presupuestos y obras sociales"
        description="Emití los presupuestos (USD 500 hasta cinco genes y USD 30 por cada gen adicional) y registrá la decisión de la obra social."
      />

      {error && <Alert variant="danger">{error}</Alert>}

      <Card className="p-0">
        <div className="px-4 pt-4"><SectionHeader title="Pendientes de presupuesto" subtitle="Estudios creados que todavía no tienen presupuesto." /></div>
        {pendientes === null ? <div className="p-4"><Skeleton etiqueta="Cargando estudios" /></div> : (
          <Table<EstudioListOut>
            columns={[
              { key: 'id', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id)}</span> },
              { key: 'paciente', header: 'Paciente', render: (e) => e.paciente },
              { key: 'patologias', header: 'Patologías', render: (e) => e.patologias || '—' },
              { key: 'genes', header: 'Genes obligatorios', render: (e) => e.genes },
              { key: 'hallazgos', header: 'Hallazgos secundarios', render: (e) => e.hallazgos || '—' },
              {
                key: 'acciones', header: 'Acción', render: (e) => (
                  <Button size="sm" variant="primary" onClick={() => abrirEmitir(e)} disabled={loading}>Emitir presupuesto</Button>
                ),
              },
            ]}
            data={pendientes}
            keyExtractor={(e) => String(e.id)}
            emptyMessage="No hay estudios pendientes de presupuesto"
          />
        )}
      </Card>

      <Modal isOpen={elegido !== null} onClose={() => setElegido(null)} title={`Presupuesto de ${elegido ? codigoEstudio(elegido.id) : ''}`}
        description={elegido ? `${elegido.paciente} · ${elegido.patologias || 'Sin patologías'} · ${elegido.genes} genes obligatorios` : undefined}>
        <form onSubmit={emitir} className="flex flex-col gap-4">
          <div className="flex items-center justify-between border-b border-[var(--color-divider)] pb-2 text-sm">
            <span>Estudio base (hasta {GENES_INCLUIDOS} genes)</span><span className="tabular-nums">{moneda(BASE_USD, 'USD')}</span>
          </div>
          <div className="flex flex-wrap items-end justify-between gap-3 border-b border-[var(--color-divider)] pb-2 text-sm">
            <div className="w-40">
              <Input label="Genes adicionales" type="number" min={0} max={999} step={1} value={genesAdicionales}
                onChange={(e) => setGenesAdicionales(Math.min(999, Math.max(0, parseInt(soloDigitos(e.target.value, 3), 10) || 0)))}
                helperText={`× ${moneda(GEN_EXTRA_USD, 'USD')}. El listado solo informa los genes obligatorios; confirmá con el médico los adicionales.`} />
            </div>
            <span className="tabular-nums">{moneda(genesAdicionales * GEN_EXTRA_USD, 'USD')}</span>
          </div>
          <Checkbox checked={hallazgos} onChange={setHallazgos} label="Incluye hallazgos secundarios" />
          <div className="flex items-center justify-between text-base font-semibold">
            <span>Total</span><span className="tabular-nums">{moneda(total, 'USD')}</span>
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setElegido(null)}>Cancelar</Button>
            <Button variant="primary" type="submit" isLoading={loading}>Emitir presupuesto</Button>
          </div>
        </form>
      </Modal>

      <Card>
        <SectionHeader title="Registrar la decisión de la obra social" subtitle="Cargá lo que respondió la obra social del paciente." />
        <div className="grid gap-4 sm:grid-cols-2">
          <Combobox
            label="Estudio"
            options={(pendientes ?? []).map((p) => ({ value: String(p.id), label: `${codigoEstudio(p.id)} · ${p.paciente}` }))}
            value={estudioDecision}
            onChange={setEstudioDecision}
            placeholder="Buscá por código o paciente"
            vacio="No hay estudios para registrar."
          />
          <Combobox
            label="Obra social"
            options={obrasSociales.map((o) => ({ value: String(o.id), label: o.nombre }))}
            value={obraSocialDecision}
            onChange={setObraSocialDecision}
            placeholder="Buscá la obra social"
            vacio="No encontramos esa obra social."
          />
        </div>
        <div className="mt-4 flex flex-wrap justify-end gap-2">
          <Button variant="destructive" disabled={!puedeDecidir} isLoading={registrando === 'Rechazada'}
            onClick={() => void registrarDecision('Rechazada')}>Registrar rechazada</Button>
          <Button variant="primary" disabled={!puedeDecidir} isLoading={registrando === 'Autorizada'}
            onClick={() => void registrarDecision('Autorizada')}>Registrar autorizada</Button>
        </div>
      </Card>

      <Card className="p-0">
        <div className="px-4 pt-4"><SectionHeader title="Decisiones registradas" /></div>
        <Table<Autorizacion>
          columns={[
            { key: 'estudio', header: 'Estudio', render: (a) => <span className="font-mono">{codigoEstudio(a.id_estudio)}</span> },
            { key: 'obra', header: 'Obra social', render: (a) => nombreObraSocial(a.id_obra_social) },
            {
              key: 'decision', header: 'Decisión', render: (a) =>
                a.resultado === 'Autorizada' ? <Tag variant="default">Autorizada</Tag> : <Tag variant="out">Rechazada</Tag>,
            },
            { key: 'fecha', header: 'Fecha', render: (a) => fecha(a.fecha_creacion) },
          ]}
          data={autorizaciones}
          keyExtractor={(a) => String(a.id_autorizacion)}
          emptyMessage="Todavía no hay decisiones registradas"
        />
      </Card>
    </div>
  );
}
