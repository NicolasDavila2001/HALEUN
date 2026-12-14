import { useLocation, useNavigate } from 'react-router-dom';
import { useConversation } from '../hooks/useConversation';
import AvatarBuho from '../components/AvatarBuho';

const statusLabels = {
  idle: 'Listo para hablar',
  recording: 'Grabando...',
  processing: 'Procesando...',
  speaking: 'El tutor está hablando',
  finished: 'Sesión finalizada',
};

export default function Conversacion() {
  const navigate = useNavigate();
  const location = useLocation();
  const state = location.state || {};
  const mode = state.mode === 'lesson' ? 'lesson' : 'free';
  const lessonId = state.lessonId;
  const interestCategoryId = state.interestCategoryId;
  const missingContext =
    (mode === 'lesson' && !lessonId) ||
    (mode === 'free' && !interestCategoryId);

  const {
    status,
    session,
    finishedResult,
    finishing,
    learnerText,
    tutorText,
    error,
    toggleRecording,
    finishConversation,
  } = useConversation({
    mode,
    lessonId,
    interestCategoryId,
  });

  const backPath = mode === 'lesson' ? '/lecciones' : '/categorias';
  const backLabel = mode === 'lesson' ? 'Volver a lecciones' : 'Volver a categorías';
  const isFinished = status === 'finished';
  const busy = status === 'processing' || status === 'speaking';
  const title =
    session?.context?.title ||
    state.lesson?.title ||
    state.category?.name ||
    'Práctica de conversación';
  const level =
    session?.context?.level?.code ||
    state.lesson?.level?.code ||
    '';
  const vocabulary =
    session?.context?.target_vocabulary ||
    state.category?.target_vocabulary ||
    [];

  return (
    <main className="flex min-h-0 flex-1 flex-col bg-background px-3 py-3 sm:px-6 sm:py-4">
      <nav className="mb-2 flex w-full shrink-0 items-center justify-between" aria-label="Navegación de conversación">
        <button
          type="button"
          onClick={() => navigate(backPath)}
          className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-bold text-white shadow-sm transition hover:bg-primary-container"
        >
          <span className="material-symbols-outlined text-[18px]">arrow_back</span>
          {backLabel}
        </button>
        <button
          type="button"
          onClick={() => navigate('/inicio')}
          className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50"
        >
          <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
          Inicio
        </button>
      </nav>

      <section className="mx-auto grid min-h-0 w-full max-w-6xl flex-1 grid-cols-1 items-center gap-3 md:grid-cols-2 md:gap-6">
        <div className="flex min-h-[160px] items-center justify-center md:min-h-0">
          <AvatarBuho
            estaGenerandoTexto={status === 'speaking'}
            estaEscuchandoUsuario={status === 'recording' || status === 'processing'}
            className="h-[min(40vh,380px)] w-full max-w-[340px] md:h-[min(64vh,520px)] md:max-w-[440px]"
          />
        </div>

        <section className="flex min-w-0 flex-col items-center justify-center gap-3" aria-label="Práctica de conversación">
          <div className="w-full rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full bg-unal-green/10 px-2.5 py-1 text-[11px] font-bold uppercase tracking-wide text-unal-green">
                <span className="material-symbols-outlined text-[14px]">
                  {mode === 'lesson' ? 'menu_book' : 'forum'}
                </span>
                {mode === 'lesson' ? 'Lección guiada' : 'Conversación libre'}
              </span>
              {level && (
                <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                  Nivel {level}
                </span>
              )}
            </div>
            <h1 className="mt-2 font-display text-lg font-bold leading-snug text-unal-navy sm:text-xl">
              {title}
            </h1>
            {(session?.context?.learning_objective || state.lesson?.learning_objective) && (
              <p className="mt-1 text-xs text-slate-500">
                {session?.context?.learning_objective || state.lesson?.learning_objective}
              </p>
            )}
            {mode === 'free' && vocabulary.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {vocabulary.slice(0, 6).map((item) => (
                  <span
                    key={item.id}
                    className="rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-semibold text-slate-600"
                  >
                    {item.word}
                  </span>
                ))}
              </div>
            )}
          </div>

          {missingContext ? (
            <div className="w-full rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
              Falta la información de la sesión. Vuelve a seleccionar una{' '}
              {mode === 'lesson' ? 'lección' : 'categoría'} para comenzar.
            </div>
          ) : isFinished ? (
            <div className="w-full rounded-2xl border border-emerald-200 bg-emerald-50 p-5 text-center">
              <span className="material-symbols-outlined text-4xl text-emerald-600">
                {finishedResult?.lesson_completed ? 'verified' : 'task_alt'}
              </span>
              <h2 className="mt-2 font-display text-lg font-bold text-emerald-900">
                {finishedResult?.lesson_completed
                  ? '¡Lección completada!'
                  : 'Conversación finalizada'}
              </h2>
              {finishedResult?.lesson_completed && (
                <p className="mt-1 text-sm text-emerald-800">
                  Puntaje registrado: {finishedResult.evaluation_score}
                </p>
              )}
              <div className="mt-4 flex flex-col justify-center gap-2 sm:flex-row">
                <button
                  type="button"
                  onClick={() => navigate(backPath)}
                  className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-bold text-white transition hover:bg-emerald-700"
                >
                  {mode === 'lesson' ? 'Seguir con lecciones' : 'Elegir otra categoría'}
                </button>
                <button
                  type="button"
                  onClick={() => navigate('/inicio')}
                  className="rounded-xl border border-emerald-300 bg-white px-4 py-2 text-sm font-bold text-emerald-800 transition hover:bg-emerald-100"
                >
                  Ir al inicio
                </button>
              </div>
            </div>
          ) : (
            <>
              <div className="flex min-h-24 w-full items-center justify-center rounded-2xl border border-neutral-200/80 bg-white/95 p-4 text-center text-sm text-slate-700 shadow-sm">
                {tutorText || 'Presiona el micrófono para empezar a hablar.'}
                <div aria-hidden="true" className="ml-3 flex shrink-0 items-center gap-1">
                  <span className="h-2 w-0.5 rounded-full bg-[#94b43b]/60" />
                  <span className="h-3.5 w-0.5 rounded-full bg-[#94b43b]/80" />
                  <span className="h-5 w-0.5 rounded-full bg-[#94b43b]" />
                  <span className="h-2.5 w-0.5 rounded-full bg-[#94b43b]/70" />
                  <span className="h-4 w-0.5 rounded-full bg-[#94b43b]" />
                </div>
              </div>

              <button
                aria-label="Grabar voz"
                className="flex h-14 w-14 items-center justify-center rounded-full bg-[#94b43b] text-white shadow-lg transition-transform hover:bg-[#85a334] active:scale-95 disabled:opacity-60"
                type="button"
                onClick={toggleRecording}
                disabled={busy || finishing}
              >
                <svg className="h-6 w-6 fill-current" viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z" />
                  <path d="M17 11a5 5 0 01-10 0H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z" />
                </svg>
              </button>

              <div className="text-center text-xs text-slate-600">
                <p>{statusLabels[status] || status}</p>
                {learnerText && <p className="mt-1">Tú: {learnerText}</p>}
                {error && <p className="mt-1 max-w-md text-red-600">{error}</p>}
              </div>

              {session && (
                <button
                  type="button"
                  onClick={finishConversation}
                  disabled={finishing || busy || status === 'recording'}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-bold text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <span className="material-symbols-outlined text-[17px]">stop_circle</span>
                  {finishing
                    ? 'Finalizando...'
                    : mode === 'lesson'
                      ? 'Finalizar y completar lección'
                      : 'Finalizar conversación'}
                </button>
              )}
            </>
          )}
        </section>
      </section>
    </main>
  );
}
