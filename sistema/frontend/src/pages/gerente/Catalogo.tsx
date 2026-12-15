// Catálogo clínico del Gerente médico (P-33): síntoma cardinal y secundarios de cada patología. Búsqueda en SNOMED con
// combobox, tipo con un control segmentado, confirmaciones con el nombre del síntoma y aviso antes de reemplazar el
// cardinal, que es único (Nielsen N1, N5, N6; Mandel 2).
import { useEffect, useRef, useState } from 'react';
import {
  Alert, Button, Card, Combobox, Label, PageHeader, SectionHeader, SegmentedControl, Skeleton, StatePill, Table, Tag,
  useConfirmar,
} from '@/components/ui';
import { avisarExito } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { useEstudios } from '@/hooks/useEstudios';
import { obtenerSintomasPatologia } from '@/services/estudios';
import type { PatologiaOut } from '@/types';

export function Catalogo() {
  const {
    listarPatologias,
    listarSintomas,
    configurarSintomasPatologia,
    loading,
    error,
  } = useEstudios();
  const [patologias, setPatologias] = useState<PatologiaOut[]>([]);
  const [patologiaSeleccionada, setPatologiaSeleccionada] = useState<PatologiaOut | null>(null);
  const [sintomas, setSintomas] = useState<Array<{ codigo: string; nombre: string; tipo: string }>>([]);
  const [busqueda, setBusqueda] = useState('');
  const [candidatos, setCandidatos] = useState<Array<{ sctid: string; termino_preferido: string }>>([]);
  const [buscando, setBuscando] = useState(false);
  const [busquedaSimulada, setBusquedaSimulada] = useState(false);
  const [elegido, setElegido] = useState<{ sctid: string; termino_preferido: string } | null>(null);
  const [nuevoSintomaTipo, setNuevoSintomaTipo] = useState<'Cardinal' | 'Secundario'>('Cardinal');
  const [guardandoSintoma, setGuardandoSintoma] = useState(false);
  const [editandoSintoma, setEditandoSintoma] = useState<{ codigo: string; nombre: string; tipo: string } | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const ultimaBusqueda = useRef(0);
  const confirmar = useConfirmar();
  type Sintoma = { codigo: string; nombre: string; tipo: string };
  const cardinalActual = (lista: Sintoma[] = sintomas) => lista.find((x) => x.tipo === 'Cardinal');
  const codigoCardinalActual = () => cardinalActual()?.codigo ?? '';

  /** Avisa que el cardinal actual se va a reemplazar (es único por patología, decisión del 2026-12-02). */
  const confirmarReemplazoCardinal = async (nuevo: string, excluir?: string) => {
    const actual = cardinalActual();
    if (!actual || actual.codigo === excluir) return true;
    return confirmar({
      titulo: '¿Reemplazar el síntoma cardinal?',
      descripcion: `«${nuevo}» pasa a ser el cardinal y «${actual.nombre}» deja de estar asociado a la patología.`,
      confirmar: 'Reemplazar cardinal',
      peligro: true,
    });
  };

  useEffect(() => {
    listarPatologias().then((data) => {
      if (data) setPatologias(data);
    }).catch(() => {});
  }, [listarPatologias]);

  const cargarSintomas = async (idPatologia: number) => {
    try {
      const data = await obtenerSintomasPatologia(idPatologia);
      setSintomas(data.map((s) => ({
        codigo: s.sctid,
        nombre: s.termino_preferido,
        tipo: s.tipo,
      })));
    } catch {
      setSintomas([]);
    }
  };

  const seleccionarPatologia = (p: PatologiaOut) => {
    setPatologiaSeleccionada(p);
    cargarSintomas(p.id_patologia);
    setEditandoSintoma(null);
  };

  // Buscador SNOMED (P-33): espera 300 ms tras el último tecleo y descarta respuestas viejas.
  useEffect(() => {
    const texto = busqueda.trim();
    const pedido = ++ultimaBusqueda.current;
    if (texto.length < 3 || (elegido && elegido.termino_preferido === texto)) {
      return undefined;
    }
    const espera = window.setTimeout(() => {
      setBuscando(true);
      listarSintomas(texto, 8)
        .then((r) => {
          if (pedido !== ultimaBusqueda.current) return;
          setCandidatos(r ? r.resultados.map((c) => ({ sctid: c.sctid, termino_preferido: c.termino_preferido })) : []);
          setBusquedaSimulada(Boolean(r?.simulado));
        })
        .finally(() => {
          if (pedido === ultimaBusqueda.current) setBuscando(false);
        });
    }, 300);
    return () => window.clearTimeout(espera);
  }, [busqueda, elegido, listarSintomas]);

  const elegirCandidato = (c: { sctid: string; termino_preferido: string }) => {
    setElegido(c);
    setBusqueda(c.termino_preferido);
    setCandidatos([]);
  };

  const aplicarResultado = (resultado: Array<{ sctid: string; termino_preferido: string; tipo: string }> | null) => {
    if (!resultado) return false;
    setSintomas(resultado.map((s) => ({ codigo: s.sctid, nombre: s.termino_preferido, tipo: s.tipo })));
    return true;
  };

  const manejarAgregarSintoma = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patologiaSeleccionada || !elegido) return;
    setAviso(null);
    const codigo = elegido.sctid;
    if (sintomas.some((s) => s.codigo === codigo)) {
      setAviso(`El síntoma ${elegido.termino_preferido} ya está en el catálogo de esta patología.`);
      return;
    }
    // El backend reemplaza la configuración completa (un cardinal + secundarios): se arma con los actuales.
    const cardinalActual = codigoCardinalActual();
    const secundariosActuales = sintomas.filter((s) => s.tipo === 'Secundario').map((s) => s.codigo);
    if (nuevoSintomaTipo === 'Secundario' && !cardinalActual) {
      setAviso('Primero definí el síntoma cardinal de la patología.');
      return;
    }
    if (nuevoSintomaTipo === 'Cardinal' && !(await confirmarReemplazoCardinal(elegido.termino_preferido))) return;
    const cardinal = nuevoSintomaTipo === 'Cardinal' ? codigo : cardinalActual;
    // ESC-08/09: el Gerente define o modifica el cardinal; el nuevo reemplaza al anterior (no se reclasifica).
    const secundarios = nuevoSintomaTipo === 'Secundario' ? [...secundariosActuales, codigo] : secundariosActuales;

    setGuardandoSintoma(true);
    try {
      const resultado = await configurarSintomasPatologia(patologiaSeleccionada.id_patologia, {
        cardinal,
        secundarios,
        nuevos: [elegido],
      });
      if (aplicarResultado(resultado)) {
        avisarExito('Síntoma agregado', `${elegido.termino_preferido} · ${nuevoSintomaTipo}`);
        setElegido(null);
        setBusqueda('');
      }
    } finally {
      setGuardandoSintoma(false);
    }
  };

  const iniciarEdicion = (sintoma: { codigo: string; nombre: string; tipo: string }) => {
    setEditandoSintoma({ ...sintoma });
    setNuevoSintomaTipo(sintoma.tipo as 'Cardinal' | 'Secundario');
    setAviso(null);
  };

  // Editar cambia el tipo del síntoma; para reemplazarlo por otro, se quita y se agrega desde SNOMED.
  const manejarActualizarSintoma = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patologiaSeleccionada || !editandoSintoma) return;
    const codigo = editandoSintoma.codigo;
    const otros = sintomas.filter((s) => s.codigo !== codigo);
    const cardinalOtro = otros.find((s) => s.tipo === 'Cardinal')?.codigo ?? '';
    const secundariosOtros = otros.filter((s) => s.tipo === 'Secundario').map((s) => s.codigo);
    const cardinal = nuevoSintomaTipo === 'Cardinal' ? codigo : cardinalOtro;
    // Pasar un secundario a cardinal reemplaza al cardinal anterior, que deja de estar asociado.
    const secundarios = nuevoSintomaTipo === 'Cardinal' ? secundariosOtros : [...secundariosOtros, codigo];
    if (!cardinal) {
      setAviso('La patología necesita un síntoma cardinal.');
      return;
    }
    if (nuevoSintomaTipo === 'Cardinal' && !(await confirmarReemplazoCardinal(editandoSintoma.nombre, codigo))) return;
    setGuardandoSintoma(true);
    try {
      const resultado = await configurarSintomasPatologia(patologiaSeleccionada.id_patologia, { cardinal, secundarios });
      if (aplicarResultado(resultado)) {
        avisarExito('Tipo actualizado', `${editandoSintoma.nombre} · ${nuevoSintomaTipo}`);
        setEditandoSintoma(null);
      }
    } finally {
      setGuardandoSintoma(false);
    }
  };

  const manejarQuitarSintoma = async (codigo: string) => {
    if (!patologiaSeleccionada) return;
    setAviso(null);
    if (sintomas.find((s) => s.codigo === codigo)?.tipo === 'Cardinal') {
      setAviso('La patología necesita un síntoma cardinal: agregá otro como cardinal para reemplazarlo.');
      return;
    }
    const nombre = sintomas.find((s) => s.codigo === codigo)?.nombre ?? codigo;
    const ok = await confirmar({
      titulo: `¿Quitar «${nombre}»?`,
      descripcion: 'Deja de usarse para validar el alta de pacientes con esta patología.',
      confirmar: 'Quitar síntoma',
      peligro: true,
    });
    if (!ok) return;

    try {
      // Reconfigurar sin el síntoma a quitar
      const otrosSintomas = sintomas.filter(s => s.codigo !== codigo);
      const cardinales = otrosSintomas.filter(s => s.tipo === 'Cardinal').map(s => s.codigo);
      const secundarios = otrosSintomas.filter(s => s.tipo === 'Secundario').map(s => s.codigo);

      const resultado = await configurarSintomasPatologia(patologiaSeleccionada!.id_patologia, {
        cardinal: cardinales[0] || '',
        secundarios,
      });
      if (resultado) {
        avisarExito('Síntoma quitado', nombre);
        setSintomas(resultado.map((s) => ({
          codigo: s.sctid,
          nombre: s.termino_preferido,
          tipo: s.tipo,
        })));
      }
    } catch {
      setAviso('No se pudo quitar el síntoma.');
    }
  };

  const opcionesSnomed = candidatos.map((c) => ({ value: c.sctid, label: c.termino_preferido, detalle: c.sctid }));
  if (elegido && !opcionesSnomed.some((o) => o.value === elegido.sctid)) {
    opcionesSnomed.unshift({ value: elegido.sctid, label: elegido.termino_preferido, detalle: elegido.sctid });
  }

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Patologías y síntomas"
        description="Definí el síntoma cardinal y los secundarios de cada patología. En el alta del paciente, la patología se asigna automáticamente solo si se cumple este catálogo (el cardinal o al menos dos secundarios) y además la sugiere el sistema externo de apoyo diagnóstico, que exige un síntoma cardinal de su propio catálogo. Si elegís un cardinal que ese sistema no reconoce como tal, el alta puede quedar bloqueada. Cuando hay al menos una asignada, el médico puede sumar otras a mano." />

      {error && <Alert variant="danger">{error}</Alert>}

      <div className="grid gap-4 lg:grid-cols-[minmax(220px,1fr)_3fr]">
        <Card>
          <SectionHeader title="Patologías" />
          {loading && patologias.length === 0 ? <Skeleton etiqueta="Cargando patologías" /> : (
            <ul className="m-0 flex list-none flex-col gap-1.5 p-0" aria-label="Patologías">
              {patologias.map((p) => {
                const activa = patologiaSeleccionada?.id_patologia === p.id_patologia;
                return (
                  <li key={p.id_patologia}>
                    <button type="button" onClick={() => seleccionarPatologia(p)} aria-pressed={activa}
                      className={cn('flex min-h-11 w-full cursor-pointer items-center rounded-lg border border-border bg-card px-3 text-left text-sm font-medium outline-none transition-colors',
                        'hover:bg-accent/50 focus-visible:ring-[3px] focus-visible:ring-ring/30', activa && 'border-primary bg-accent text-accent-foreground')}>
                      {p.nombre}
                    </button>
                  </li>
                );
              })}
              {patologias.length === 0 && <li className="text-sm text-muted-foreground">No hay patologías registradas.</li>}
            </ul>
          )}
        </Card>

        <Card className="min-w-0">
          <SectionHeader title={patologiaSeleccionada ? `Síntomas de ${patologiaSeleccionada.nombre}` : 'Elegí una patología'}
            subtitle={patologiaSeleccionada ? undefined : 'Sus síntomas aparecen acá para revisarlos o editarlos.'} />
          {patologiaSeleccionada && (
            <Table<Sintoma>
              columns={[
                { key: 'nombre', header: 'Síntoma', render: (x) => x.nombre },
                { key: 'codigo', header: 'Código SNOMED', render: (x) => <span className="font-mono text-xs">{x.codigo}</span> },
                { key: 'tipo', header: 'Tipo', render: (x) => <StatePill variant={x.tipo === 'Cardinal' ? 'default' : 'muted'}>{x.tipo}</StatePill> },
                {
                  key: 'acciones', header: 'Acciones', render: (x) => (
                    <span className="flex gap-1">
                      <Button size="sm" variant="ghost" onClick={() => iniciarEdicion(x)}>Cambiar tipo</Button>
                      <Button size="sm" variant="ghost" onClick={() => void manejarQuitarSintoma(x.codigo)}>Quitar</Button>
                    </span>
                  ),
                },
              ]}
              data={sintomas}
              keyExtractor={(x) => x.codigo}
              emptyMessage="Esta patología todavía no tiene síntomas"
            />
          )}
          {aviso && <Alert variant="warn">{aviso}</Alert>}
          {patologiaSeleccionada && (editandoSintoma ? (
            <form onSubmit={manejarActualizarSintoma} className="mt-4 flex flex-wrap items-end gap-3 border-t border-[var(--color-divider)] pt-4">
              <div className="flex flex-col gap-1.5">
                <span className="text-sm font-medium">{editandoSintoma.nombre}</span>
                <SegmentedControl ariaLabel="Tipo de síntoma" value={nuevoSintomaTipo}
                  options={[{ value: 'Cardinal', label: 'Cardinal' }, { value: 'Secundario', label: 'Secundario' }]}
                  onChange={(v) => setNuevoSintomaTipo(v as 'Cardinal' | 'Secundario')} />
              </div>
              <Button variant="ghost" onClick={() => setEditandoSintoma(null)}>Cancelar</Button>
              <Button variant="primary" type="submit" isLoading={guardandoSintoma}>Guardar tipo</Button>
            </form>
          ) : (
            <form onSubmit={manejarAgregarSintoma} className="mt-4 grid items-end gap-3 border-t border-[var(--color-divider)] pt-4 md:grid-cols-[2fr_auto_auto]">
              <div className="flex flex-col gap-1">
                <Combobox
                  label="Agregar síntoma desde SNOMED"
                  options={opcionesSnomed}
                  value={elegido?.sctid ?? ''}
                  onChange={(v) => {
                    const c = candidatos.find((x) => x.sctid === v) ?? (elegido?.sctid === v ? elegido : null);
                    if (c) elegirCandidato(c); else setElegido(null);
                  }}
                  onBuscar={(t) => { setBusqueda(t); setElegido(null); if (t.trim().length < 3) setCandidatos([]); }}
                  cargando={buscando}
                  placeholder="Buscá el síntoma, por ejemplo fiebre"
                  buscarPlaceholder="Escribí al menos 3 letras"
                  vacio={busqueda.trim().length < 3 ? 'Escribí al menos 3 letras.' : 'No encontramos ese síntoma en SNOMED.'}
                />
                {busquedaSimulada && <Tag variant="pend">Simulado</Tag>}
              </div>
              <div className="flex flex-col gap-1.5">
                <Label>Tipo</Label>
                <SegmentedControl ariaLabel="Tipo del síntoma nuevo" value={nuevoSintomaTipo}
                  options={[{ value: 'Cardinal', label: 'Cardinal' }, { value: 'Secundario', label: 'Secundario' }]}
                  onChange={(v) => setNuevoSintomaTipo(v as 'Cardinal' | 'Secundario')} />
              </div>
              <Button variant="primary" type="submit" disabled={!elegido} isLoading={guardandoSintoma}>Agregar síntoma</Button>
            </form>
          ))}
        </Card>
      </div>
    </div>
  );
}
