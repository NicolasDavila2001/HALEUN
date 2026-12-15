import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import NachoLecc from '../assets/Nacho_Lecc.png';
import { getLessonApi, getLessonsApi } from '../services/api';

const filters = [
  { id: 'all', label: 'Todos', icon: 'auto_stories' },
  { id: 'vocabulary', label: 'Vocabulario', icon: 'spellcheck' },
  { id: 'grammar', label: 'Gramática', icon: 'rule' },
  { id: 'roleplay', label: 'Roleplay', icon: 'theater_comedy' },
];

const typeMeta = {
  vocabulary: {
    label: 'Vocabulario',
    className: 'bg-blue-50 text-[#0d3b66] border-blue-200',
    icon: 'spellcheck',
  },
  grammar: {
    label: 'Gramática',
    className: 'bg-amber-50 text-amber-800 border-amber-200',
    icon: 'rule',
  },
  roleplay: {
    label: 'Roleplay',
    className: 'bg-purple-50 text-purple-800 border-purple-200',
    icon: 'theater_comedy',
  },
};

const statusMeta = {
  completed: {
    label: 'Completada',
    className: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    icon: 'check_circle',
  },
  available: {
    label: 'Disponible',
    className: 'bg-blue-50 text-blue-700 border-blue-200',
    icon: 'play_circle',
  },
  locked: {
    label: 'Bloqueada',
    className: 'bg-slate-100 text-slate-500 border-slate-200',
    icon: 'lock',
  },
};

function LessonContent({ lesson }) {
  const content = lesson.content || {};

  if (lesson.lesson_type === 'roleplay') {
    const scenario = content.scenario;
    return (
      <div className="space-y-3">
        {scenario && (
          <div className="rounded-xl border border-purple-200 bg-purple-50/60 p-4">
            <p className="text-xs font-bold uppercase tracking-wide text-purple-700">
              Escenario
            </p>
            <h4 className="mt-1 font-display text-lg font-bold text-unal-navy">
              {scenario.scenario_title}
            </h4>
            <p className="mt-1 text-sm text-slate-600">
              Rol: <span className="font-semibold">{scenario.character_role}</span>
            </p>
            <p className="mt-2 text-sm text-slate-700">{scenario.roleplay_context}</p>
          </div>
        )}
        {content.topics?.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {content.topics.map((topic) => (
              <span
                key={topic.id}
                className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-600"
              >
                {topic.name}
              </span>
            ))}
          </div>
        )}
      </div>
    );
  }

  if (lesson.lesson_type === 'grammar') {
    return (
      <div className="space-y-3">
        {content.topics?.map((topic) => (
          <div key={topic.id} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
              {topic.name}
            </p>
            <h4 className="mt-1 font-display text-base font-bold text-unal-navy">
              {topic.rule_name}
            </h4>
            <p className="mt-2 rounded-lg bg-white px-3 py-2 font-mono text-sm text-slate-700">
              {topic.structure_formula}
            </p>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {content.topics?.map((topic) => (
        <div key={topic.id} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
          <div className="flex items-center justify-between gap-3">
            <h4 className="font-display text-lg font-bold text-unal-navy">
              {topic.word}
            </h4>
            <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
              {topic.name}
            </span>
          </div>
          <p className="mt-1 text-sm text-slate-600">{topic.definition}</p>
          {topic.example_sentence && (
            <p className="mt-2 border-l-2 border-unal-green pl-3 text-sm italic text-slate-700">
              {topic.example_sentence}
            </p>
          )}
        </div>
      ))}
    </div>
  );
}

export default function Lecciones() {
  const navigate = useNavigate();
  const [lessons, setLessons] = useState([]);
  const [filter, setFilter] = useState('all');
  const [reloadKey, setReloadKey] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedLesson, setSelectedLesson] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState(null);

  useEffect(() => {
    let cancelled = false;

    async function loadLessons() {
      setLoading(true);
      setError(null);
      try {
        const data = await getLessonsApi({
        });
        if (!cancelled) {
          setLessons(data);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadLessons();

    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  const visibleLessons = useMemo(
    () => (
      filter === 'all'
        ? lessons
        : lessons.filter((lesson) => lesson.lesson_type === filter)
    ),
    [filter, lessons],
  );

  const unitGroups = useMemo(() => {
    const groups = new Map();
    visibleLessons.forEach((lesson) => {
      const unitId = lesson.unit?.id || 'unknown';
      if (!groups.has(unitId)) {
        groups.set(unitId, {
          id: unitId,
          title: lesson.unit?.title || 'Unidad',
          level: lesson.level,
          lessons: [],
        });
      }
      groups.get(unitId).lessons.push(lesson);
    });
    return Array.from(groups.values());
  }, [visibleLessons]);

  async function openLesson(lesson) {
    if (lesson.status === 'locked') {
      return;
    }

    setSelectedLesson(lesson);
    setDetailLoading(true);
    setDetailError(null);

    try {
      const detail = await getLessonApi(lesson.id);
      setSelectedLesson(detail);
    } catch (err) {
      setDetailError(err.message);
    } finally {
      setDetailLoading(false);
    }
  }

  function beginConversation() {
    if (!selectedLesson) {
      return;
    }

    navigate('/conversacion', {
      state: {
        mode: 'lesson',
        lessonId: selectedLesson.id,
        lesson: selectedLesson,
      },
    });
  }

  return (
    <div className="relative flex min-h-0 flex-1 w-full flex-col bg-background">
      <div className="flex w-full shrink-0 items-center justify-between px-4 py-2 sm:px-8">
        <button
          type="button"
          onClick={() => navigate('/modelos', { state: { returnTo: '/lecciones' } })}
          className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-bold text-white shadow-sm transition hover:bg-primary-container"
        >
          <span className="material-symbols-outlined text-[18px]">arrow_back</span>
          Volver a modelos
        </button>
        <button
          type="button"
          onClick={() => navigate('/inicio')}
          className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50"
        >
          <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
          Inicio
        </button>
      </div>

      <div className="flex w-full flex-col justify-between gap-3 border-b border-slate-200/70 bg-white/60 px-4 py-3.5 sm:px-8 md:flex-row md:items-center">
        <div>
          <h2 className="font-display text-xl font-bold text-[#0d3b66] sm:text-2xl">
            Selecciona una lección
          </h2>
          <p className="text-xs text-slate-500">
            Practica la ruta guiada de tu nivel con el tutor conversacional
          </p>
        </div>
        <div className="flex max-w-full flex-wrap items-center gap-1 rounded-xl border border-slate-200/80 bg-slate-100 p-1">
          {filters.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setFilter(item.id)}
              className={`flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-all ${
                filter === item.id
                  ? 'bg-[#176c3f] text-white shadow-sm'
                  : 'text-slate-600 hover:bg-white/70 hover:text-[#0d3b66]'
              }`}
            >
              <span className="material-symbols-outlined text-[15px]">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </div>
      </div>

      <div className="min-h-0 w-full flex-1 overflow-y-auto px-4 py-5 sm:px-8">
        {loading && (
          <div className="flex items-center justify-center py-16 text-sm font-semibold text-slate-500">
            <span className="material-symbols-outlined mr-2 animate-spin">progress_activity</span>
            Cargando lecciones...
          </div>
        )}

        {!loading && error && (
          <div className="mx-auto max-w-xl rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <p>{error}</p>
            <button
              type="button"
              onClick={() => setReloadKey((value) => value + 1)}
              className="mt-3 rounded-lg bg-red-600 px-3 py-1.5 text-xs font-bold text-white"
            >
              Reintentar
            </button>
          </div>
        )}

        {!loading && !error && visibleLessons.length === 0 && (
          <div className="mx-auto max-w-xl rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm">
            <span className="material-symbols-outlined text-4xl text-slate-300">school</span>
            <p className="mt-2 text-sm font-semibold text-slate-600">
              No hay lecciones disponibles para este filtro.
            </p>
          </div>
        )}

        {!loading && !error && visibleLessons.length > 0 && (
          <div className="space-y-6">
            {unitGroups.map((unit) => {
              const completed = unit.lessons.filter(
                (lesson) => lesson.status === 'completed',
              ).length;
              const progress = Math.round((completed / unit.lessons.length) * 100);

              return (
                <section key={unit.id} aria-labelledby={`unit-${unit.id}`}>
                  <div className="mb-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <p className="text-xs font-bold uppercase tracking-wide text-unal-green">
                          {unit.level
                            ? `${unit.level.code} · ${unit.level.name}`
                            : 'Nivel CEFR'}
                        </p>
                        <h3 id={`unit-${unit.id}`} className="mt-1 font-display text-lg font-bold text-unal-navy">
                          {unit.title}
                        </h3>
                      </div>
                      <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-600">
                        {completed} de {unit.lessons.length} completadas
                      </span>
                    </div>
                    <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-unal-green transition-all"
                        style={{ width: `${progress}%` }}
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                    {unit.lessons.map((lesson) => {
                      const type = typeMeta[lesson.lesson_type] || typeMeta.vocabulary;
                      const status = statusMeta[lesson.status] || statusMeta.locked;
                      const locked = lesson.status === 'locked';

                      return (
                        <button
                          key={lesson.id}
                          type="button"
                          onClick={() => openLesson(lesson)}
                          disabled={locked}
                          className={`flex flex-col justify-between rounded-xl border border-slate-200/90 bg-white p-4 text-left shadow-sm transition-all ${
                            locked
                              ? 'cursor-not-allowed opacity-70'
                              : 'hover:-translate-y-0.5 hover:shadow-md'
                          }`}
                        >
                          <div>
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="inline-block rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-slate-700">
                                Lección {lesson.order_index}
                              </span>
                              <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide ${type.className}`}>
                                <span className="material-symbols-outlined text-[13px]">{type.icon}</span>
                                {type.label}
                              </span>
                              <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide ${status.className}`}>
                                <span className="material-symbols-outlined text-[13px]">{status.icon}</span>
                                {status.label}
                              </span>
                            </div>
                            <h4 className="mt-2.5 font-display text-base font-bold leading-snug text-[#0d3b66]">
                              {lesson.title}
                            </h4>
                            <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                              {lesson.learning_objective}
                            </p>
                          </div>
                          <span className="mt-4 flex w-full items-center justify-center gap-1.5 rounded-lg bg-[#176c3f] px-4 py-2 text-xs font-bold text-white shadow-sm">
                            {locked ? 'Completa la anterior' : lesson.status === 'completed' ? 'Repasar' : 'Comenzar'}
                            <span className="material-symbols-outlined text-[15px]">
                              {locked ? 'lock' : 'arrow_forward'}
                            </span>
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </section>
              );
            })}
          </div>
        )}
      </div>

      <div className="pointer-events-none relative z-10 flex h-52 w-full shrink-0 justify-center sm:h-64">
        <img
          src={NachoLecc}
          alt="Nacho saludando debajo de las lecciones"
          className="h-full w-auto max-w-full object-contain object-bottom drop-shadow-sm"
        />
      </div>

      {selectedLesson && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
          role="presentation"
          onMouseDown={() => setSelectedLesson(null)}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="lesson-detail-title"
            className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-5 shadow-2xl sm:p-6"
            onMouseDown={(event) => event.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                  {selectedLesson.unit?.title} · {typeMeta[selectedLesson.lesson_type]?.label}
                </p>
                <h3 id="lesson-detail-title" className="mt-1 font-display text-2xl font-bold text-unal-navy">
                  {selectedLesson.title}
                </h3>
                <p className="mt-1 text-sm text-slate-600">
                  {selectedLesson.learning_objective}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedLesson(null)}
                aria-label="Cerrar detalle"
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-slate-100 text-slate-500 transition hover:bg-slate-200"
              >
                <span className="material-symbols-outlined text-[20px]">close</span>
              </button>
            </div>

            <div className="mt-5">
              {detailLoading && (
                <p className="text-sm font-semibold text-slate-500">Cargando contenido...</p>
              )}
              {detailError && (
                <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{detailError}</p>
              )}
              {!detailLoading && !detailError && <LessonContent lesson={selectedLesson} />}
            </div>

            <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
              <button
                type="button"
                onClick={() => setSelectedLesson(null)}
                className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-600 transition hover:bg-slate-50"
              >
                Cerrar
              </button>
              <button
                type="button"
                onClick={beginConversation}
                disabled={detailLoading}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#176c3f] px-4 py-2 text-sm font-bold text-white shadow-sm transition hover:bg-[#125732] disabled:cursor-not-allowed disabled:opacity-60"
              >
                Iniciar conversación
                <span className="material-symbols-outlined text-[18px]">mic</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
