import { useCallback, useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { adminCrudApi } from '../services/api';

const sections = {
  curriculum: { title: 'Currículo y lecciones', description: 'Gestiona unidades y lecciones del currículo.', icon: 'menu_book', resources: [
    ['units', 'Unidades', [['level', 'ID del nivel', 'number'], ['title', 'Título'], ['order_index', 'Orden', 'number'], ['objective', 'Objetivo', 'textarea']]],
    ['vocabulary-lessons', 'Lecciones de vocabulario', [['unit', 'ID de unidad', 'number'], ['title', 'Título'], ['order_index', 'Orden', 'number'], ['learning_objective', 'Objetivo de aprendizaje', 'textarea']]],
    ['grammar-lessons', 'Lecciones de gramática', [['unit', 'ID de unidad', 'number'], ['title', 'Título'], ['order_index', 'Orden', 'number'], ['learning_objective', 'Objetivo de aprendizaje', 'textarea']]],
    ['roleplay-scenarios', 'Escenarios de conversación', [['scenario_title', 'Título'], ['character_role', 'Rol'], ['roleplay_context', 'Contexto', 'textarea']]],
    ['roleplay-lessons', 'Lecciones de conversación', [['unit', 'ID de unidad', 'number'], ['title', 'Título'], ['order_index', 'Orden', 'number'], ['learning_objective', 'Objetivo de aprendizaje', 'textarea'], ['roleplay_scenario', 'ID del escenario', 'number']]],
  ]},
  users: { title: 'Usuarios y acceso', description: 'Administra cuentas, acceso y restricciones.', icon: 'group', resources: [
    ['users', 'Usuarios', [['username', 'Usuario'], ['email', 'Correo institucional', 'email'], ['name', 'Nombre'], ['is_active', 'Cuenta activa', 'checkbox'], ['is_restricted', 'Acceso restringido', 'checkbox'], ['password', 'Contraseña (solo para crear o cambiar)', 'password']]],
  ]},
  levels: { title: 'Niveles e idiomas', description: 'Configura idiomas disponibles y niveles de dominio.', icon: 'stairs', resources: [
    ['languages', 'Idiomas', [['name', 'Nombre'], ['code', 'Código']]],
    ['levels', 'Niveles', [['language', 'ID del idioma', 'number'], ['code', 'Código'], ['name', 'Nombre'], ['description', 'Descripción', 'textarea'], ['display_order', 'Orden', 'number']]],
  ]},
  exams: { title: 'Exámenes', description: 'Administra exámenes diagnósticos y de unidad.', icon: 'quiz', resources: [
    ['diagnostic-exams', 'Exámenes diagnósticos', [['language', 'ID del idioma', 'number'], ['max_score', 'Puntaje máximo', 'number'], ['passing_score', 'Puntaje para aprobar', 'number']]],
    ['unit-exams', 'Exámenes de unidad', [['unit', 'ID de unidad', 'number'], ['max_score', 'Puntaje máximo', 'number'], ['passing_score', 'Puntaje para aprobar', 'number']]],
    ['questions', 'Preguntas', [['exam', 'ID del examen', 'number'], ['question_text', 'Enunciado', 'textarea'], ['order_index', 'Orden', 'number']]],
    ['options', 'Opciones de respuesta', [['question', 'ID de pregunta', 'number'], ['text', 'Opción', 'text'], ['correct', 'Es correcta', 'checkbox']]],
  ]},
};

function ResourcePanel({ resource, title, fields }) {
  const [rows, setRows] = useState([]);
  const [editing, setEditing] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');
  const load = useCallback(async () => {
    setBusy(true); setError('');
    try { setRows(await adminCrudApi(resource)); } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }, [resource]);
  useEffect(() => { load(); }, [load]);
  const save = async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(form.entries());
    fields.forEach(([key, , type]) => { if (type === 'checkbox') payload[key] = form.has(key); });
    try {
      await adminCrudApi(resource, { method: editing?.id ? 'PATCH' : 'POST', id: editing?.id, body: payload });
      setEditing(null); await load();
    } catch (e) { setError(e.message); }
  };
  const remove = async (row) => {
    if (!window.confirm(`¿Eliminar el registro ${row.id}?`)) return;
    try { await adminCrudApi(resource, { method: 'DELETE', id: row.id }); await load(); }
    catch (e) { setError(e.message); }
  };
  const labelFor = (key) => fields.find(([field]) => field === key)?.[1] || key;
  return <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3"><div><h2 className="text-lg font-bold text-unal-navy">{title}</h2><p className="text-xs text-slate-500">{rows.length} registros</p></div><button type="button" onClick={() => setEditing({})} className="rounded-xl bg-unal-green px-4 py-2 text-sm font-bold text-white hover:bg-emerald-700">Crear registro</button></div>
    {error && <p role="alert" className="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
    {editing && <form onSubmit={save} className="mb-5 grid gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-2">{fields.map(([key, label, type]) => <label key={key} className="text-sm font-semibold text-slate-700">{label}{type === 'textarea' ? <textarea name={key} defaultValue={editing[key] ?? ''} required className="mt-1 block w-full rounded-lg border-slate-300" /> : <input name={key} type={type || 'text'} defaultValue={type === 'checkbox' ? undefined : editing[key] ?? ''} defaultChecked={type === 'checkbox' ? Boolean(editing[key]) : undefined} required={key === 'password' ? !editing.id : true} className="mt-1 block w-full rounded-lg border-slate-300" />}</label>)}<div className="flex gap-2 sm:col-span-2"><button className="rounded-lg bg-unal-green px-4 py-2 text-sm font-bold text-white">Guardar</button><button type="button" onClick={() => setEditing(null)} className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-bold">Cancelar</button></div></form>}
    {busy ? <p className="py-8 text-center text-sm text-slate-500">Cargando registros…</p> : rows.length === 0 ? <p className="py-8 text-center text-sm text-slate-500">No hay registros disponibles.</p> : <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b text-slate-500"><th className="p-3">ID</th>{fields.filter(([key]) => key !== 'password').map(([key]) => <th className="p-3" key={key}>{labelFor(key)}</th>)}<th className="p-3">Acciones</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id} className="border-b last:border-0"><td className="p-3">{row.id}</td>{fields.filter(([key]) => key !== 'password').map(([key, , type]) => <td className="max-w-64 truncate p-3" key={key}>{type === 'checkbox' ? (row[key] ? 'Sí' : 'No') : String(row[key] ?? '—')}</td>)}<td className="whitespace-nowrap p-3"><button onClick={() => setEditing(row)} className="mr-3 font-bold text-unal-navy">Editar</button><button onClick={() => remove(row)} className="font-bold text-unal-maroon">Eliminar</button></td></tr>)}</tbody></table></div>}
  </section>;
}

export default function AdminManagement() {
  const navigate = useNavigate(); const { pathname } = useLocation();
  const key = pathname.split('/').filter(Boolean).at(-1);
  const section = sections[key] || sections.curriculum;
  return <main className="flex-1 bg-gradient-to-b from-[#f8fafc] via-[#f0f7ea]/35 to-[#f8fafc] px-4 py-6 sm:px-8"><div className="mx-auto max-w-6xl"><div className="mb-6 flex items-start justify-between"><div><p className="text-sm font-semibold uppercase tracking-wider text-unal-green">Administración</p><h1 className="text-2xl font-bold text-unal-navy">{section.title}</h1><p className="mt-1 text-sm text-slate-500">{section.description}</p></div><button onClick={() => navigate('/inicio')} className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-unal-navy">Volver</button></div><div className="space-y-5">{section.resources.map(([resource, title, fields]) => <ResourcePanel key={resource} resource={resource} title={title} fields={fields} />)}</div></div></main>;
}
