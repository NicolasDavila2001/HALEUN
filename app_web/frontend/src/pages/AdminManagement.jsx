import { useCallback, useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { adminCrudApi } from '../services/api';

const sections = {
  curriculum: { title: 'Currículo y lecciones', description: 'Gestiona unidades y lecciones del currículo.', icon: 'menu_book', resources: [
    ['units', 'Unidades', [['level', 'Nivel', 'level'], ['title', 'Título'], ['order_index', 'Orden', 'number'], ['objective', 'Objetivo', 'textarea']]],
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
  ]},
};

function ResourcePanel({ resource, title, fields, onManageQuestions }) {
  const [rows, setRows] = useState([]);
  const [editing, setEditing] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');
  const [levels, setLevels] = useState([]);
  const load = useCallback(async () => {
    setBusy(true); setError('');
    try {
      const data = await adminCrudApi(resource);
      setRows(data);
      if (resource === 'units') setLevels(await adminCrudApi('levels'));
    } catch (e) { setError(e.message); }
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
    {editing && <form onSubmit={save} className="mb-5 grid gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-2">{fields.map(([key, label, type]) => <label key={key} className="text-sm font-semibold text-slate-700">{label}{type === 'textarea' ? <textarea name={key} defaultValue={editing[key] ?? ''} required className="mt-1 block w-full rounded-lg border-slate-300" /> : type === 'level' ? <select name={key} defaultValue={editing[key] ?? ''} required className="mt-1 block w-full rounded-lg border-slate-300"><option value="">Selecciona un nivel</option>{levels.map((level) => <option key={level.id} value={level.id}>{level.code} — {level.name}</option>)}</select> : <input name={key} type={type || 'text'} defaultValue={type === 'checkbox' ? undefined : editing[key] ?? ''} defaultChecked={type === 'checkbox' ? Boolean(editing[key]) : undefined} required={type === 'checkbox' ? false : key === 'password' ? !editing.id : true} className="mt-1 block w-full rounded-lg border-slate-300" />}</label>)}<div className="flex gap-2 sm:col-span-2"><button className="rounded-lg bg-unal-green px-4 py-2 text-sm font-bold text-white">Guardar</button><button type="button" onClick={() => setEditing(null)} className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-bold">Cancelar</button></div></form>}
    {busy ? <p className="py-8 text-center text-sm text-slate-500">Cargando registros…</p> : rows.length === 0 ? <p className="py-8 text-center text-sm text-slate-500">No hay registros disponibles.</p> : <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b text-slate-500">{fields.filter(([key]) => key !== 'password').map(([key]) => <th className="p-3" key={key}>{labelFor(key)}</th>)}<th className="p-3">Acciones</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id} className="border-b last:border-0">{fields.filter(([key]) => key !== 'password').map(([key, , type]) => <td className="max-w-64 truncate p-3" key={key}>{type === 'checkbox' ? (row[key] ? 'Sí' : 'No') : type === 'level' ? (levels.find((level) => Number(level.id) === Number(row[key]))?.code || '—') : String(row[key] ?? '—')}</td>)}<td className="whitespace-nowrap p-3"><button onClick={() => setEditing(row)} className="mr-3 font-bold text-unal-navy">Editar</button>{onManageQuestions && <button onClick={() => onManageQuestions(row)} className="mr-3 font-bold text-unal-green">Editar preguntas</button>}<button onClick={() => remove(row)} className="font-bold text-unal-maroon">Eliminar</button></td></tr>)}</tbody></table></div>}
  </section>;
}

function ExamQuestionManager({ exam, onClose }) {
  const [questions, setQuestions] = useState([]);
  const [options, setOptions] = useState([]);
  const [editingQuestion, setEditingQuestion] = useState(null);
  const [editingOption, setEditingOption] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');
  const load = useCallback(async () => {
    setBusy(true); setError('');
    try {
      const [allQuestions, allOptions] = await Promise.all([adminCrudApi('questions'), adminCrudApi('options')]);
      const belongingQuestions = allQuestions.filter((question) => Number(question.exam) === Number(exam.id));
      const questionIds = new Set(belongingQuestions.map((question) => question.id));
      setQuestions(belongingQuestions);
      setOptions(allOptions.filter((option) => questionIds.has(Number(option.question))));
    } catch (loadError) { setError(loadError.message); }
    finally { setBusy(false); }
  }, [exam.id]);
  useEffect(() => { load(); }, [load]);

  const saveQuestion = async (event) => {
    event.preventDefault(); const data = new FormData(event.currentTarget);
    const body = { exam: exam.id, question_text: data.get('question_text'), order_index: Number(data.get('order_index')) };
    try { await adminCrudApi('questions', { method: editingQuestion?.id ? 'PATCH' : 'POST', id: editingQuestion?.id, body }); setEditingQuestion(null); await load(); }
    catch (saveError) { setError(saveError.message); }
  };
  const saveOption = async (event) => {
    event.preventDefault(); const data = new FormData(event.currentTarget);
    const body = { question: editingOption.question, text: data.get('text'), correct: data.has('correct') };
    try { await adminCrudApi('options', { method: editingOption.id ? 'PATCH' : 'POST', id: editingOption.id, body }); setEditingOption(null); await load(); }
    catch (saveError) { setError(saveError.message); }
  };
  const remove = async (resource, item, label) => {
    if (!window.confirm(`¿Eliminar ${label}?`)) return;
    try { await adminCrudApi(resource, { method: 'DELETE', id: item.id }); await load(); }
    catch (deleteError) { setError(deleteError.message); }
  };

  return <section className="rounded-2xl border-2 border-unal-green/30 bg-white p-5 shadow-sm sm:p-6">
    <div className="mb-5 flex flex-wrap items-start justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-wider text-unal-green">Preguntas y respuestas</p><h2 className="text-xl font-bold text-unal-navy">{exam.language ? 'Examen diagnóstico' : 'Examen por unidad'}</h2><p className="mt-1 text-sm text-slate-500">Administra las preguntas y sus opciones de respuesta.</p></div><button onClick={onClose} className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-bold text-slate-600">Cerrar</button></div>
    {error && <p role="alert" className="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
    <button onClick={() => setEditingQuestion({})} className="mb-4 rounded-xl bg-unal-green px-4 py-2 text-sm font-bold text-white">Agregar pregunta</button>
    {editingQuestion && <form onSubmit={saveQuestion} className="mb-5 grid gap-3 rounded-xl bg-slate-50 p-4 sm:grid-cols-[1fr_120px_auto]"><label className="text-sm font-semibold text-slate-700">Enunciado<textarea name="question_text" defaultValue={editingQuestion.question_text || ''} required className="mt-1 block w-full rounded-lg border-slate-300" /></label><label className="text-sm font-semibold text-slate-700">Orden<input name="order_index" type="number" min="1" defaultValue={editingQuestion.order_index || questions.length + 1} required className="mt-1 block w-full rounded-lg border-slate-300" /></label><div className="flex items-end gap-2"><button className="rounded-lg bg-unal-green px-4 py-2 text-sm font-bold text-white">Guardar</button><button type="button" onClick={() => setEditingQuestion(null)} className="rounded-lg border px-3 py-2 text-sm">Cancelar</button></div></form>}
    {busy ? <p className="py-8 text-center text-sm text-slate-500">Cargando preguntas…</p> : questions.length === 0 ? <p className="rounded-xl bg-slate-50 p-5 text-center text-sm text-slate-500">Este examen aún no tiene preguntas.</p> : <div className="space-y-4">{questions.map((question) => <article key={question.id} className="rounded-xl border border-slate-200 p-4"><div className="flex flex-wrap items-start justify-between gap-3"><div><span className="mr-2 text-xs font-bold text-unal-green">Pregunta {question.order_index}</span><p className="font-semibold text-slate-800">{question.question_text}</p></div><div className="flex gap-3 text-sm"><button onClick={() => setEditingQuestion(question)} className="font-bold text-unal-navy">Editar</button><button onClick={() => remove('questions', question, 'la pregunta y sus respuestas')} className="font-bold text-unal-maroon">Eliminar</button></div></div>
      <div className="mt-3 space-y-2">{options.filter((option) => Number(option.question) === Number(question.id)).map((option) => <div key={option.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-50 px-3 py-2 text-sm"><span><span className={`mr-2 inline-block h-2 w-2 rounded-full ${option.correct ? 'bg-emerald-500' : 'bg-slate-300'}`} />{option.text}{option.correct && <strong className="ml-2 text-xs text-emerald-700">Correcta</strong>}</span><span><button onClick={() => setEditingOption(option)} className="mr-3 font-semibold text-unal-navy">Editar</button><button onClick={() => remove('options', option, 'la respuesta')} className="font-semibold text-unal-maroon">Eliminar</button></span></div>)}
      {editingOption && editingOption.question === question.id && <form onSubmit={saveOption} className="flex flex-wrap items-end gap-3 rounded-lg bg-slate-50 p-3"><label className="min-w-[220px] flex-1 text-sm font-semibold text-slate-700">Respuesta<input name="text" defaultValue={editingOption.text || ''} required className="mt-1 block w-full rounded-lg border-slate-300" /></label><label className="flex items-center gap-2 pb-2 text-sm"><input name="correct" type="checkbox" defaultChecked={Boolean(editingOption.correct)} />Respuesta correcta</label><button className="rounded-lg bg-unal-green px-4 py-2 text-sm font-bold text-white">Guardar</button><button type="button" onClick={() => setEditingOption(null)} className="rounded-lg border px-3 py-2 text-sm">Cancelar</button></form>}
      <button onClick={() => setEditingOption({ question: question.id })} className="mt-2 text-sm font-bold text-unal-green">+ Agregar respuesta</button></div></article>)}</div>}
  </section>;
}

export default function AdminManagement() {
  const navigate = useNavigate(); const { pathname } = useLocation();
  const [selectedExam, setSelectedExam] = useState(null);
  const key = pathname.split('/').filter(Boolean).at(-1);
  const section = sections[key] || sections.curriculum;
  return <main className="flex-1 bg-gradient-to-b from-[#f8fafc] via-[#f0f7ea]/35 to-[#f8fafc] px-4 py-6 sm:px-8"><div className="mx-auto max-w-6xl"><div className="mb-6 flex items-start justify-between"><div><p className="text-sm font-semibold uppercase tracking-wider text-unal-green">Administración</p><h1 className="text-2xl font-bold text-unal-navy">{section.title}</h1><p className="mt-1 text-sm text-slate-500">{section.description}</p></div><button onClick={() => navigate('/inicio')} className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-unal-navy">Volver</button></div><div className="space-y-5">{section.resources.map(([resource, title, fields]) => <ResourcePanel key={resource} resource={resource} title={title} fields={fields} onManageQuestions={key === 'exams' ? setSelectedExam : undefined} />)}{selectedExam && <ExamQuestionManager exam={selectedExam} onClose={() => setSelectedExam(null)} />}</div></div></main>;
}
