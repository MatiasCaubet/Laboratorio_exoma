// Información familiar del Paciente (O46; fase 06, features 7 y 8). La usan el alta y la página de Información
// familiar. Es la fuente del Familiograma, pero es un dato distinto (D-11). Plan: plans/features/pacientes/plan-familiograma.md.
import { useEffect, useState } from 'react';
import { Alert, Button, Input, Modal, Select, SelectChips, Switch, Table, useConfirmar } from '@/components/ui';
import { BuscadorSintomas } from '@/components/sintomas/BuscadorSintomas';
import { ApiError } from '@/services/api';
import { listarPatologias } from '@/services/estudios';
import { pacientesService } from '@/services/pacientes';
import type { Parentesco, PatologiaOut, SexoFamiliar } from '@/types';
import type { FamiliarEditable } from './familiares';
import { LARGO, soloNombre, validarNombre } from '@/lib/validaciones';

const OPCIONES_SEXO: Array<{ value: SexoFamiliar | ''; label: string }> = [
  { value: '', label: 'Sin indicar' },
  { value: 'mujer', label: 'Mujer' },
  { value: 'hombre', label: 'Hombre' },
  { value: 'no_identificado', label: 'No identificado' },
];

let contador = 0;
const nuevaClave = () => `f-${Date.now()}-${(contador += 1)}`;

const VACIO: Omit<FamiliarEditable, 'clave'> = {
  codigo_parentesco: 0,
  parentesco: '',
  nombre: '',
  apellido: '',
  sexo: '',
  edad: '',
  fallecido: false,
  sintomas: [],
  diagnosticos: [],
};

type ErroresFamiliar = Partial<Record<'codigo_parentesco' | 'nombre' | 'apellido' | 'edad', string>>;

/** Prevalidación del cliente, por campo; el backend repite todas las reglas (422 con el motivo por campo). */
function validarFamiliar(f: Omit<FamiliarEditable, 'clave'>): ErroresFamiliar {
  const errores: ErroresFamiliar = {};
  if (!f.codigo_parentesco) errores.codigo_parentesco = 'Elegí el parentesco.';
  const eNombre = validarNombre(f.nombre, 'el nombre');
  if (eNombre) errores.nombre = eNombre;
  const eApellido = validarNombre(f.apellido, 'el apellido');
  if (eApellido) errores.apellido = eApellido;
  if (f.edad.trim() !== '') {
    if (!/^\d{1,3}([.,]\d{1,2})?$/.test(f.edad.trim())) errores.edad = 'La edad es un número de años, con hasta dos decimales (por ejemplo 0,5).';
    else {
      const edad = Number(f.edad.replace(',', '.'));
      if (!Number.isFinite(edad) || edad < 0 || edad > 130) errores.edad = 'La edad debe estar entre 0 y 130 años.';
    }
  }
  return errores;
}

interface Props {
  familiares: FamiliarEditable[];
  onChange: (familiares: FamiliarEditable[]) => void;
  disabled?: boolean;
}

export function EditorInformacionFamiliar({ familiares, onChange, disabled }: Props) {
  const [parentescos, setParentescos] = useState<Parentesco[]>([]);
  const [patologias, setPatologias] = useState<PatologiaOut[]>([]);
  const [errorCatalogo, setErrorCatalogo] = useState<string | null>(null);
  const [editando, setEditando] = useState<FamiliarEditable | null>(null);
  const [erroresModal, setErroresModal] = useState<ErroresFamiliar>({});

  useEffect(() => {
    let activo = true;
    pacientesService.parentescos()
      .then((r) => activo && setParentescos(r.parentescos))
      .catch((e) => activo && setErrorCatalogo(
        e instanceof ApiError ? `No se pudo cargar el catálogo de parentescos: ${e.detail}` : 'No se pudo cargar el catálogo de parentescos.',
      ));
    listarPatologias().then((r) => activo && setPatologias(r)).catch(() => undefined);
    return () => {
      activo = false;
    };
  }, []);

  const confirmar = useConfirmar();
  const quitar = async (f: FamiliarEditable) => {
    const ok = await confirmar({
      titulo: `¿Quitar a ${f.nombre} ${f.apellido}?`,
      descripcion: 'Se quita de la información familiar. El cambio se aplica recién cuando guardes.',
      confirmar: 'Quitar pariente',
      peligro: true,
    });
    if (ok) onChange(familiares.filter((x) => x.clave !== f.clave));
  };

  const abrirNuevo = () => {
    setErroresModal({});
    setEditando({ clave: nuevaClave(), ...VACIO });
  };

  const guardarModal = () => {
    if (!editando) return;
    const faltan = validarFamiliar(editando);
    setErroresModal(faltan);
    if (Object.keys(faltan).length) return;
    const existe = familiares.some((f) => f.clave === editando.clave);
    onChange(existe ? familiares.map((f) => (f.clave === editando.clave ? editando : f)) : [...familiares, editando]);
    setEditando(null);
  };

  const cambiar = <K extends keyof FamiliarEditable>(campo: K, valor: FamiliarEditable[K]) => {
    setEditando((actual) => (actual ? { ...actual, [campo]: valor } : actual));
    setErroresModal((actual) => ({ ...actual, [campo]: undefined } as ErroresFamiliar));
  };
  /** Al salir de un campo se valida ese campo (vacío o no), igual que en el alta. */
  const alSalirModal = (campo: keyof ErroresFamiliar) => () => {
    if (!editando) return;
    setErroresModal((actual) => ({ ...actual, [campo]: validarFamiliar(editando)[campo] }));
  };

  return (
    <>
      {errorCatalogo && <Alert variant="warn">{errorCatalogo}</Alert>}
      <Table<FamiliarEditable>
        columns={[
          { key: 'parentesco', header: 'Parentesco', render: (f) => f.parentesco },
          {
            key: 'nombre', header: 'Nombre', render: (f) => (
              <>
                {f.nombre} {f.apellido}
                {(f.edad || f.fallecido) && (
                  <span className="block text-xs text-muted-foreground">
                    {f.edad && `${f.edad} años`}{f.edad && f.fallecido && ' · '}{f.fallecido && 'Fallecido/a'}
                  </span>
                )}
              </>
            ),
          },
          { key: 'sintomas', header: 'Síntomas', render: (f) => (f.sintomas.length ? f.sintomas.map((x) => x.termino_preferido).join(', ') : '—') },
          { key: 'diagnosticos', header: 'Diagnóstico conocido', render: (f) => (f.diagnosticos.length ? f.diagnosticos.map((d) => d.nombre).join(', ') : '—') },
          {
            key: 'acciones', header: 'Acciones', render: (f) => (
              <span className="flex gap-1 whitespace-nowrap">
                <Button size="sm" variant="ghost" type="button" disabled={disabled}
                  onClick={() => { setErroresModal({}); setEditando(f); }} aria-label={`Editar a ${f.nombre} ${f.apellido}`}>
                  Editar
                </Button>
                <Button size="sm" variant="ghost" type="button" disabled={disabled} onClick={() => void quitar(f)}
                  aria-label={`Quitar a ${f.nombre} ${f.apellido}`}>
                  Quitar
                </Button>
              </span>
            ),
          },
        ]}
        data={familiares}
        keyExtractor={(f) => f.clave}
        emptyMessage="Sin parientes cargados"
      />
      <div style={{ display: 'flex', gap: '12px', alignItems: 'center', marginTop: '12px', flexWrap: 'wrap' }}>
        <Button type="button" onClick={abrirNuevo} disabled={disabled || parentescos.length === 0}>
          Agregar pariente
        </Button>
        <span className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>
          El módulo deduce los vínculos: para abuelos, tíos o primos de un lado cargá antes al progenitor de ese lado,
          con su sexo.
        </span>
      </div>

      <Modal isOpen={editando !== null} onClose={() => setEditando(null)} title="Pariente" size="lg">
        {editando && (
          <form onSubmit={(e) => {
            // El diálogo está en un portal, pero el submit sube por el árbol de React: no debe enviar el alta.
            e.preventDefault();
            e.stopPropagation();
            guardarModal();
          }}>
            <div className="grid-2">
              <Select
                label="Parentesco"
                required
                error={erroresModal.codigo_parentesco}
                placeholder="Elegí el parentesco"
                value={editando.codigo_parentesco ? String(editando.codigo_parentesco) : ''}
                options={parentescos.map((p) => ({ value: String(p.id), label: p.parentesco }))}
                onChange={(e) => {
                  const p = parentescos.find((x) => x.id === Number(e.target.value));
                  setEditando((a) => (a && p ? { ...a, codigo_parentesco: p.id, parentesco: p.parentesco } : a));
                  setErroresModal((a) => ({ ...a, codigo_parentesco: undefined }));
                }}
              />
              <Select
                label="Sexo"
                value={editando.sexo}
                options={OPCIONES_SEXO}
                onChange={(e) => cambiar('sexo', e.target.value as SexoFamiliar | '')}
              />
              <Input label="Nombre" required value={editando.nombre} maxLength={LARGO.nombre} error={erroresModal.nombre}
                onChange={(e) => cambiar('nombre', soloNombre(e.target.value))} onBlur={alSalirModal('nombre')} />
              <Input label="Apellido" required value={editando.apellido} maxLength={LARGO.nombre} error={erroresModal.apellido}
                onChange={(e) => cambiar('apellido', soloNombre(e.target.value))} onBlur={alSalirModal('apellido')} />
              <Input label="Edad (años)" inputMode="decimal" placeholder="Opcional" value={editando.edad} maxLength={6} error={erroresModal.edad}
                onChange={(e) => cambiar('edad', e.target.value.replace(/[^\d.,]/g, ''))} onBlur={alSalirModal('edad')} />
              <div style={{ display: 'flex', alignItems: 'flex-end' }}>
                <Switch checked={editando.fallecido} onChange={(v) => cambiar('fallecido', v)} label="Fallecido/a" />
              </div>
            </div>
            <div className="form-group">
              <BuscadorSintomas
                seleccionados={editando.sintomas}
                onAgregar={(s) => cambiar('sintomas', editando.sintomas.some((x) => x.sctid === s.sctid)
                  ? editando.sintomas : [...editando.sintomas, s])}
                onQuitar={(sctid) => cambiar('sintomas', editando.sintomas.filter((x) => x.sctid !== sctid))}
              />
            </div>
            <SelectChips
              label="Diagnóstico conocido"
              helperText="Patologías del catálogo. Opcional."
              options={patologias.map((p) => ({ value: p.id_patologia, label: p.nombre }))}
              value={editando.diagnosticos.map((d) => d.id_patologia)}
              onChange={(valores) => cambiar('diagnosticos', patologias
                .filter((p) => valores.includes(p.id_patologia))
                .map((p) => ({ id_patologia: p.id_patologia, nombre: p.nombre })))}
            />
            <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: 'var(--space-lg)' }}>
              <Button type="button" variant="ghost" onClick={() => setEditando(null)}>Cancelar</Button>
              <Button type="submit" variant="primary">Aceptar</Button>
            </div>
          </form>
        )}
      </Modal>
    </>
  );
}
