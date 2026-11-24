import { useEffect, useState } from 'react';
import { Card, SectionHeader, Tag, StatePill, Button, Input, Label, Skeleton } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import { obtenerSintomasPatologia } from '@/services/estudios';
import type { PatologiaOut } from '@/types';

export function Catalogo() {
  const {
    listarPatologias,
    configurarSintomasPatologia,
    loading,
    error,
  } = useEstudios();
  const [patologias, setPatologias] = useState<PatologiaOut[]>([]);
  const [patologiaSeleccionada, setPatologiaSeleccionada] = useState<PatologiaOut | null>(null);
  const [sintomas, setSintomas] = useState<Array<{ codigo: string; nombre: string; tipo: string }>>([]);
  const [nuevoSintomaCodigo, setNuevoSintomaCodigo] = useState('');
  const [nuevoSintomaNombre, setNuevoSintomaNombre] = useState('');
  const [nuevoSintomaTipo, setNuevoSintomaTipo] = useState<'Cardinal' | 'Secundario'>('Cardinal');
  const [guardandoSintoma, setGuardandoSintoma] = useState(false);
  const [editandoSintoma, setEditandoSintoma] = useState<{ codigo: string; nombre: string; tipo: string } | null>(null);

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

  const manejarAgregarSintoma = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patologiaSeleccionada) return;
    if (!nuevoSintomaCodigo.trim() || !nuevoSintomaNombre.trim()) return;

    // Validar que el código SCTID sea numérico
    if (!/^\d+$/.test(nuevoSintomaCodigo.trim())) {
      alert('El código SCTID debe ser numérico');
      return;
    }

    setGuardandoSintoma(true);
    try {
      // El backend reemplaza la configuración completa (un cardinal + secundarios):
      // se arma a partir de los síntomas actuales para no borrar los existentes.
      const codigo = nuevoSintomaCodigo.trim();
      const otros = sintomas.filter((s) => s.codigo !== codigo);
      const cardinalActual = otros.find((s) => s.tipo === 'Cardinal')?.codigo ?? '';
      const secundariosActuales = otros.filter((s) => s.tipo === 'Secundario').map((s) => s.codigo);
      const cardinal = nuevoSintomaTipo === 'Cardinal' ? codigo : cardinalActual;
      const secundarios = nuevoSintomaTipo === 'Secundario'
        ? [...secundariosActuales, codigo]
        // Un nuevo cardinal reemplaza al anterior, que pasa a secundario para no perderlo.
        : [...secundariosActuales, ...(cardinalActual ? [cardinalActual] : [])];

      const resultado = await configurarSintomasPatologia(patologiaSeleccionada.id_patologia, {
        cardinal,
        secundarios,
      });
      if (resultado) {
        setSintomas(resultado.map((s) => ({
          codigo: s.sctid,
          nombre: s.termino_preferido,
          tipo: s.tipo,
        })));
        setNuevoSintomaCodigo('');
        setNuevoSintomaNombre('');
      }
    } finally {
      setGuardandoSintoma(false);
    }
  };

  const iniciarEdicion = (sintoma: { codigo: string; nombre: string; tipo: string }) => {
    setEditandoSintoma({ ...sintoma });
    setNuevoSintomaCodigo(sintoma.codigo);
    setNuevoSintomaNombre(sintoma.nombre);
    setNuevoSintomaTipo(sintoma.tipo as 'Cardinal' | 'Secundario');
  };

  const manejarActualizarSintoma = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patologiaSeleccionada || !editandoSintoma) return;
    if (!nuevoSintomaCodigo.trim() || !nuevoSintomaNombre.trim()) return;

    if (!/^\d+$/.test(nuevoSintomaCodigo.trim())) {
      alert('El código SCTID debe ser numérico');
      return;
    }

    setGuardandoSintoma(true);
    try {
      // Para editar, se reconfigura la patología reemplazando el síntoma editado por el nuevo valor.
      const codigo = nuevoSintomaCodigo.trim();
      const otrosSintomas = sintomas.filter((s) => s.codigo !== editandoSintoma.codigo && s.codigo !== codigo);
      const otrosCardinales = otrosSintomas.filter((s) => s.tipo === 'Cardinal').map((s) => s.codigo);
      const otrosSecundarios = otrosSintomas.filter((s) => s.tipo === 'Secundario').map((s) => s.codigo);

      const finalCardinal = nuevoSintomaTipo === 'Cardinal' ? codigo : (otrosCardinales[0] ?? '');
      const finalSecundarios = nuevoSintomaTipo === 'Secundario' ? [...otrosSecundarios, codigo] : otrosSecundarios;

      const resultado = await configurarSintomasPatologia(patologiaSeleccionada!.id_patologia, {
        cardinal: finalCardinal,
        secundarios: finalSecundarios,
      });
      if (resultado) {
        setSintomas(resultado.map((s) => ({
          codigo: s.sctid,
          nombre: s.termino_preferido,
          tipo: s.tipo,
        })));
        setEditandoSintoma(null);
        setNuevoSintomaCodigo('');
        setNuevoSintomaNombre('');
      }
    } finally {
      setGuardandoSintoma(false);
    }
  };

  const manejarQuitarSintoma = async (codigo: string) => {
    if (!patologiaSeleccionada) return;
    if (!confirm(`¿Quitar el síntoma ${codigo}?`)) return;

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
        setSintomas(resultado.map((s) => ({
          codigo: s.sctid,
          nombre: s.termino_preferido,
          tipo: s.tipo,
        })));
      }
    } catch {
      alert('Error al quitar el síntoma');
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Patologías y síntomas</h1>
        <p className="page-subtitle">Catálogo de síntomas cardinales y secundarios que El sistema usa para validar el alta del paciente. La patología sospechada la informa otra API (P-19), no este catálogo.</p>
      </div>

      {error && <div style={{ color: 'var(--color-danger-text)', padding: '0 20px 12px' }}>{error}</div>}

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '20px', alignItems: 'flex-start' }}>
        <Card style={{ flex: '1 1 260px' }}>
          <SectionHeader title="Patologías" tag={<Tag variant="bd">1 · BD: patologías</Tag>} />
          {loading ? (
            <Skeleton etiqueta="Cargando" />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {patologias.map((p) => (
                <a
                  key={p.id_patologia}
                  href="#"
                  className="pat"
                  onClick={(e) => {
                    e.preventDefault();
                    seleccionarPatologia(p);
                  }}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '12px',
                    borderRadius: '6px',
                    border: '1px solid var(--color-border)',
                    fontSize: 'var(--text-md)',
                    textDecoration: 'none',
                    color: 'var(--color-text)',
                    minHeight: '44px',
                    boxSizing: 'border-box',
                    background: (patologiaSeleccionada?.id_patologia ?? -1) === p.id_patologia ? 'var(--color-success-bg)' : 'var(--color-card-bg)',
                    borderColor: (patologiaSeleccionada?.id_patologia ?? -1) === p.id_patologia ? 'var(--color-primary)' : 'var(--color-border)',
                  }}
                >
                  <span style={{ fontWeight: 600 }}>{p.nombre}</span>
                  <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>{p.id_patologia} síntomas</span>
                </a>
              ))}
              {patologias.length === 0 && <p style={{ padding: '12px', color: 'var(--color-text-muted)' }}>No hay patologías registradas.</p>}
            </div>
          )}
        </Card>

        <Card style={{ flex: '3 1 420px', minWidth: 0 }}>
          <SectionHeader title={patologiaSeleccionada ? `Síntomas asociados a ${patologiaSeleccionada.nombre}` : 'Seleccione una patología'} tag={<Tag variant="bd">2 · BD: síntomas SNOMED por patología</Tag>} />
          <div style={{ overflowX: 'auto' }}>
            <table>
              <thead>
                <tr>
                  <th>Código SNOMED</th>
                  <th>Síntoma</th>
                  <th>Tipo</th>
                  <th>Acción</th>
                </tr>
              </thead>
              <tbody>
                {sintomas.map((item) => (
                  <tr key={item.codigo}>
                    <td style={{ fontFamily: 'IBM Plex Mono' }}>{item.codigo}</td>
                    <td>{item.nombre}</td>
                    <td>
                      {item.tipo === 'Cardinal' ? (
                        <StatePill variant="default">{item.tipo}</StatePill>
                      ) : (
                        <StatePill variant="muted">{item.tipo}</StatePill>
                      )}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <a
                          href="#"
                          style={{ color: 'var(--color-primary)', fontSize: 'var(--text-sm)' }}
                          onClick={(e) => {
                            e.preventDefault();
                            iniciarEdicion(item);
                          }}
                        >
                          Editar
                        </a>
                        <span style={{ color: 'var(--color-text-muted)' }}>{' · '}</span>
                        <a
                          href="#"
                          style={{ color: 'var(--color-danger-text)', fontSize: 'var(--text-sm)' }}
                          onClick={(e) => {
                            e.preventDefault();
                            manejarQuitarSintoma(item.codigo);
                          }}
                        >
                          Quitar
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
                {sintomas.length === 0 && patologiaSeleccionada && (
                  <tr>
                    <td colSpan={4} style={{ padding: '12px', color: 'var(--color-text-muted)', textAlign: 'center' }}>
                      No hay síntomas asociados a esta patología.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          {editandoSintoma ? (
            <form onSubmit={manejarActualizarSintoma} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '12px', alignItems: 'end', paddingTop: '6px', borderTop: '1px solid var(--color-divider)' }}>
              <div>
                <Label>Código SNOMED</Label>
                <Input
                  label="Código SNOMED"
                  placeholder="[código]"
                  value={nuevoSintomaCodigo}
                  onChange={(e) => setNuevoSintomaCodigo(e.target.value)}
                />
              </div>
              <div>
                <Label>Síntoma</Label>
                <Input
                  label="Síntoma"
                  placeholder="[Descripción]"
                  value={nuevoSintomaNombre}
                  onChange={(e) => setNuevoSintomaNombre(e.target.value)}
                />
              </div>
              <div>
                <Label>Tipo</Label>
                <select
                  className="in"
                  value={nuevoSintomaTipo}
                  onChange={(e) => setNuevoSintomaTipo(e.target.value as 'Cardinal' | 'Secundario')}
                >
                  <option value="Cardinal">Cardinal</option>
                  <option value="Secundario">Secundario</option>
                </select>
              </div>
              <Button variant="primary" type="submit" disabled={guardandoSintoma || !nuevoSintomaCodigo.trim() || !nuevoSintomaNombre.trim()}>
                {guardandoSintoma ? 'Guardando…' : 'Actualizar síntoma'}
              </Button>
              <Button variant="secondary" type="button" onClick={() => setEditandoSintoma(null)}>Cancelar</Button>
            </form>
          ) : (
            <form onSubmit={manejarAgregarSintoma} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '12px', alignItems: 'end', paddingTop: '6px', borderTop: '1px solid var(--color-divider)' }}>
              <div>
                <Label>Código SNOMED</Label>
                <Input
                  label="Código SNOMED"
                  placeholder="[código]"
                  value={nuevoSintomaCodigo}
                  onChange={(e) => setNuevoSintomaCodigo(e.target.value)}
                />
              </div>
              <div>
                <Label>Síntoma</Label>
                <Input
                  label="Síntoma"
                  placeholder="[Descripción]"
                  value={nuevoSintomaNombre}
                  onChange={(e) => setNuevoSintomaNombre(e.target.value)}
                />
              </div>
              <div>
                <Label>Tipo</Label>
                <select
                  className="in"
                  value={nuevoSintomaTipo}
                  onChange={(e) => setNuevoSintomaTipo(e.target.value as 'Cardinal' | 'Secundario')}
                >
                  <option value="Cardinal">Cardinal</option>
                  <option value="Secundario">Secundario</option>
                </select>
              </div>
              <Button variant="primary" type="submit" disabled={guardandoSintoma || !nuevoSintomaCodigo.trim() || !nuevoSintomaNombre.trim()}>
                {guardandoSintoma ? 'Guardando…' : 'Agregar síntoma'}
              </Button>
            </form>
          )}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center', marginTop: '12px' }}>
            <Tag variant="src">3 · FUENTE: gerente médico</Tag>
            <Tag variant="bd">4 · BD: guarda síntoma</Tag>
            <Tag variant="out">5 · SALIDA: catálogo para el médico</Tag>
          </div>
        </Card>
      </div>

      <div style={{ padding: '12px', borderRadius: '8px', background: 'var(--color-card-bg)', border: '1px solid var(--color-border)', fontSize: 'var(--text-xs)', lineHeight: 1.5, color: 'var(--color-text)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <span style={{ fontWeight: 600, fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>Flujo de datos</span>
        <span><Tag variant="bd">1</Tag> Lectura de las cinco patologías del alcance.</span>
        <span><Tag variant="bd">2</Tag> Lectura de los síntomas SNOMED de la patología elegida, con tipo cardinal o secundario. Códigos y denominaciones desde la API SNOMED del equipo (D-09), contrato a definir.</span>
        <span><Tag variant="src">3</Tag> El gerente médico carga o edita los síntomas.</span>
        <span><Tag variant="bd">4</Tag> Escritura del catálogo actualizado.</span>
        <span><Tag variant="out">5</Tag> El catálogo se usa en el alta de paciente para validar un síntoma cardinal o dos secundarios. No es la fuente de la patología sospechada.</span>
        <span><Tag variant="pend">P-01 · P-09</Tag> Regla para asintomáticos y quién da de alta a los gerentes médicos: pendientes.</span>
        <span><Tag variant="pend">P-28</Tag> Estrategia CDSS pendiente.</span>
        <span><Tag variant="pend">P-33</Tag> El catálogo usa SCTID de SNOMED (decisión de fase 07).</span>
      </div>
    </div>
  );
}