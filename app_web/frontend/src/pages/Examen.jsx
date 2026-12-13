import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import NachoTest from '../assets/Nacho_test.png';
import { useAuth } from '../context/AuthContext';
import {
  getExamApi,
  getExamResultsApi,
  getExamsApi,
  submitExamApi,
} from '../services/api';

function formatExamTitle(exam) {
  if (!exam) return 'Examen';
  if (exam.exam_type === 'diagnostic') {
    return `Examen Diagnóstico (${exam.language?.name || 'Idioma'})`;
  }
  if (exam.exam_type === 'unit') {
    return `Examen de Unidad: ${exam.unit?.title || 'Unidad'}`;
  }
  return `Examen #${exam.id}`;
}

export default function Examen() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user, refreshProfile } = useAuth();

  const [exams, setExams] = useState([]);
  const [resultsHistory, setResultsHistory] = useState({
    unit_exam_results: [],
    diagnostic_exam_results: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Active exam-taking state
  const [activeExam, setActiveExam] = useState(null);
  const [loadingExam, setLoadingExam] = useState(false);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [submissionResult, setSubmissionResult] = useState(null);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [examsData, resultsData] = await Promise.all([
        getExamsApi(),
        getExamResultsApi(),
      ]);
      setExams(Array.isArray(examsData) ? examsData : []);
      setResultsHistory(
        resultsData || { unit_exam_results: [], diagnostic_exam_results: [] }
      );
      return Array.isArray(examsData) ? examsData : [];
    } catch (err) {
      setError(err.message || 'No fue posible cargar los exámenes.');
      return [];
    } finally {
      setLoading(false);
    }
  }, []);

  const startExam = useCallback(async (examId) => {
    setLoadingExam(true);
    setError('');
    setSubmissionResult(null);
    try {
      const detail = await getExamApi(examId);
      setActiveExam(detail);
      setCurrentIndex(0);
      setSelectedAnswers({});
    } catch (err) {
      setError(err.message || 'No fue posible iniciar el examen.');
    } finally {
      setLoadingExam(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      const loadedExams = await loadOverview();
      if (!active) return;

      const requestedId = Number(searchParams.get('examId'));
      const requestedType = searchParams.get('type');
      const requestedUnitId = Number(searchParams.get('unitId'));

      if (requestedId) {
        await startExam(requestedId);
      } else if (requestedType === 'unit' && requestedUnitId) {
        const match = loadedExams.find(
          (item) => item.exam_type === 'unit' && item.unit?.id === requestedUnitId
        );
        if (match) {
          await startExam(match.id);
        }
      } else if (requestedType === 'diagnostic') {
        const match = loadedExams.find((item) => item.exam_type === 'diagnostic');
        if (match) {
          await startExam(match.id);
        }
      }
    })();
    return () => {
      active = false;
    };
  }, [loadOverview, searchParams, startExam]);

  const currentLevel = user?.learner?.level;
  const latestDiagnostic = resultsHistory.diagnostic_exam_results?.[0] || null;
  const diagnosticExam = useMemo(
    () => exams.find((exam) => exam.exam_type === 'diagnostic') || null,
    [exams]
  );
  const unitExams = useMemo(
    () => exams.filter((exam) => exam.exam_type === 'unit'),
    [exams]
  );

  const questions = activeExam?.questions || [];
  const currentQuestion = questions[currentIndex] || null;
  const answeredCount = Object.keys(selectedAnswers).length;
  const allAnswered = questions.length > 0 && answeredCount === questions.length;

  const handleSelectOption = (questionId, optionId) => {
    setSelectedAnswers((prev) => ({
      ...prev,
      [questionId]: optionId,
    }));
  };

  const handleSubmitExam = async () => {
    if (!activeExam || !allAnswered || submitting) return;
    setSubmitting(true);
    setError('');
    try {
      const payload = questions.map((q) => ({
        question_id: q.id,
        option_id: selectedAnswers[q.id],
      }));
      const result = await submitExamApi(activeExam.id, payload);
      setSubmissionResult({
        ...result,
        exam_type: activeExam.exam_type,
        exam_title: formatExamTitle(activeExam),
        max_score: activeExam.max_score,
      });
      setActiveExam(null);
      await Promise.all([loadOverview(), refreshProfile()]);
    } catch (err) {
      setError(err.message || 'No fue posible enviar el examen.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleBackToList = () => {
    setActiveExam(null);
    setSubmissionResult(null);
    setError('');
  };

  // 1. Vista presentando el examen (pregunta por pregunta)
  if (activeExam) {
    const progressPct = questions.length
      ? Math.round(((currentIndex + 1) / questions.length) * 100)
      : 0;

    return (
      <main className="flex min-h-0 flex-1 flex-col overflow-y-auto bg-background px-3 py-3 sm:px-6 sm:py-4">
        <div className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-4">
          <div className="flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={handleBackToList}
              className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50 cursor-pointer"
            >
              <span className="material-symbols-outlined text-[18px]">arrow_back</span>
              Salir del examen
            </button>
            <span className="rounded-full bg-unal-navy/10 px-3 py-1 text-xs font-bold text-unal-navy">
              {answeredCount} / {questions.length} respondidas
            </span>
          </div>

          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
            <div className="mb-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h1 className="font-display text-lg font-bold text-unal-navy sm:text-xl">
                  {formatExamTitle(activeExam)}
                </h1>
                <span className="text-xs font-semibold text-slate-500">
                  Pregunta {currentIndex + 1} de {questions.length}
                </span>
              </div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-unal-green transition-all duration-300"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            {questions.length === 0 ? (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
                Este examen aún no tiene preguntas configuradas.
              </div>
            ) : (
              <>
                <div className="mb-4 flex flex-wrap gap-1.5">
                  {questions.map((q, idx) => {
                    const isAnswered = Boolean(selectedAnswers[q.id]);
                    const isCurrent = idx === currentIndex;
                    return (
                      <button
                        key={q.id}
                        type="button"
                        onClick={() => setCurrentIndex(idx)}
                        className={`h-8 w-8 rounded-lg text-xs font-bold transition cursor-pointer ${
                          isCurrent
                            ? 'bg-unal-navy text-white ring-2 ring-unal-navy/30'
                            : isAnswered
                              ? 'bg-unal-green/15 text-unal-green-dark border border-unal-green/40'
                              : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                        }`}
                      >
                        {idx + 1}
                      </button>
                    );
                  })}
                </div>

                {currentQuestion && (
                  <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-4 sm:p-5">
                    <p className="text-base font-bold text-slate-900 sm:text-lg">
                      {currentIndex + 1}. {currentQuestion.question_text}
                    </p>
                    <div className="mt-4 flex flex-col gap-2.5">
                      {currentQuestion.options.map((option) => {
                        const isSelected = selectedAnswers[currentQuestion.id] === option.id;
                        return (
                          <button
                            key={option.id}
                            type="button"
                            onClick={() => handleSelectOption(currentQuestion.id, option.id)}
                            className={`flex items-center gap-3 rounded-xl border p-3.5 text-left text-sm transition cursor-pointer ${
                              isSelected
                                ? 'border-unal-green bg-unal-green-light font-semibold text-unal-navy shadow-xs'
                                : 'border-slate-200 bg-white text-slate-700 hover:border-unal-navy/40 hover:bg-slate-50'
                            }`}
                          >
                            <span
                              className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full border ${
                                isSelected
                                  ? 'border-unal-green bg-unal-green text-white'
                                  : 'border-slate-300 bg-white'
                              }`}
                            >
                              {isSelected && (
                                <span className="material-symbols-outlined text-[14px]">check</span>
                              )}
                            </span>
                            <span>{option.text}</span>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}

                {error && (
                  <div role="alert" className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700">
                    {error}
                  </div>
                )}

                <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
                  <button
                    type="button"
                    disabled={currentIndex === 0}
                    onClick={() => setCurrentIndex((prev) => Math.max(0, prev - 1))}
                    className="inline-flex h-10 items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-slate-700 transition hover:bg-slate-50 disabled:opacity-40 cursor-pointer"
                  >
                    <span className="material-symbols-outlined text-[18px]">chevron_left</span>
                    Anterior
                  </button>

                  {currentIndex < questions.length - 1 ? (
                    <button
                      type="button"
                      onClick={() => setCurrentIndex((prev) => Math.min(questions.length - 1, prev + 1))}
                      className="inline-flex h-10 items-center gap-1.5 rounded-xl bg-unal-navy px-5 text-sm font-bold text-white shadow-sm transition hover:bg-unal-navy-dark cursor-pointer"
                    >
                      Siguiente
                      <span className="material-symbols-outlined text-[18px]">chevron_right</span>
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={!allAnswered || submitting}
                      onClick={handleSubmitExam}
                      className="inline-flex h-10 items-center gap-2 rounded-xl bg-unal-green px-5 text-sm font-bold text-white shadow-sm transition hover:bg-unal-green-dark disabled:opacity-50 cursor-pointer"
                    >
                      <span className="material-symbols-outlined text-[18px]">task_alt</span>
                      {submitting ? 'Calificando...' : 'Finalizar y enviar examen'}
                    </button>
                  )}
                </div>
              </>
            )}
          </section>
        </div>
      </main>
    );
  }

  // 2. Vista de resultado recién enviado
  if (submissionResult) {
    const isDiagnostic = submissionResult.exam_type === 'diagnostic';
    const approved = submissionResult.approved;
    const scorePct = submissionResult.max_score
      ? Math.round((submissionResult.score / submissionResult.max_score) * 100)
      : 0;

    return (
      <main className="flex min-h-0 flex-1 flex-col overflow-y-auto bg-background px-3 py-3 sm:px-6 sm:py-4">
        <div className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-4">
          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={handleBackToList}
              className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50 cursor-pointer"
            >
              <span className="material-symbols-outlined text-[18px]">arrow_back</span>
              Ver todos los exámenes
            </button>
            <button
              type="button"
              onClick={() => navigate('/inicio')}
              className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-unal-navy px-4 text-sm font-bold text-white shadow-sm transition hover:bg-unal-navy-dark cursor-pointer"
            >
              <span>Ir al inicio</span>
              <span className="material-symbols-outlined text-[18px]">home</span>
            </button>
          </div>

          <section className="grid flex-1 grid-cols-1 items-stretch gap-4 lg:grid-cols-2 lg:gap-5">
            <div className="flex flex-col justify-center gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <header>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-unal-green-light px-3 py-1 text-xs font-bold uppercase tracking-wide text-unal-green-dark">
                  <span className="material-symbols-outlined text-[15px]">analytics</span>
                  Resultado registrado
                </span>
                <h1 className="mt-2 font-display text-2xl font-black text-unal-navy">
                  {submissionResult.exam_title}
                </h1>
              </header>

              <div className="rounded-2xl border border-slate-100 bg-slate-50 p-4">
                <div className="mb-2 flex items-center justify-between text-xs font-bold text-slate-700">
                  <span className="uppercase tracking-wide text-slate-500">Puntaje obtenido</span>
                  <span className="text-base font-black text-unal-navy">
                    {submissionResult.score} / {submissionResult.max_score} ({scorePct}%)
                  </span>
                </div>
                <div className="h-2.5 overflow-hidden rounded-full bg-slate-200">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      isDiagnostic || approved ? 'bg-unal-green' : 'bg-amber-500'
                    }`}
                    style={{ width: `${Math.min(100, scorePct)}%` }}
                  />
                </div>
                <p className="mt-2 text-xs text-slate-600">
                  Respuestas correctas: <strong>{submissionResult.correct_count}</strong> de{' '}
                  <strong>{submissionResult.total_questions}</strong>
                  {!isDiagnostic && (
                    <> · Puntaje mínimo de aprobación: <strong>{submissionResult.passing_score}</strong></>
                  )}
                </p>
              </div>

              {isDiagnostic ? (
                <div className="rounded-xl border border-unal-green/30 bg-unal-green-light p-4 text-sm text-unal-navy">
                  <p className="font-bold">
                    Nivel CEFR asignado:{' '}
                    {submissionResult.level_assessed
                      ? `${submissionResult.level_assessed.code} — ${submissionResult.level_assessed.name}`
                      : 'Sin asignar'}
                  </p>
                  <p className="mt-1 text-xs text-slate-600">
                    Tu ruta de lecciones y conversaciones se ha actualizado automáticamente a este nivel.
                  </p>
                </div>
              ) : (
                <div
                  className={`rounded-xl border p-4 text-sm ${
                    approved
                      ? 'border-unal-green/30 bg-unal-green-light text-unal-green-dark'
                      : 'border-amber-200 bg-amber-50 text-amber-800'
                  }`}
                >
                  <p className="font-bold">
                    {approved ? '¡Unidad aprobada!' : 'Aún no alcanzas el puntaje mínimo'}
                  </p>
                  <p className="mt-1 text-xs">
                    {approved
                      ? 'Has superado satisfactoriamente la evaluación de esta unidad.'
                      : 'Repasa las lecciones de la unidad e intenta el examen nuevamente.'}
                  </p>
                </div>
              )}
            </div>

            <div className="flex min-h-[360px] flex-col items-center justify-center rounded-2xl bg-gradient-to-b from-blue-50/80 to-white p-4 text-center border border-slate-200/70">
              <img
                alt="Mascota Búho UNAL"
                className="h-[min(48vh,400px)] w-full max-w-[380px] object-contain drop-shadow-lg"
                src={NachoTest}
              />
              <div className="mt-2 text-center">
                <p className="text-3xl font-black tracking-tight text-unal-blue">
                  {isDiagnostic
                    ? `LEVEL ${submissionResult.level_assessed?.code || '-'}`
                    : approved
                      ? 'APPROVED'
                      : 'TRY AGAIN'}
                </p>
              </div>
            </div>
          </section>
        </div>
      </main>
    );
  }

  // 3. Vista principal: exámenes disponibles + resumen/historial
  return (
    <main className="flex min-h-0 flex-1 flex-col overflow-y-auto bg-background px-3 py-3 sm:px-6 sm:py-4">
      <div className="flex w-full flex-1 flex-col">
        <div className="mb-3 flex shrink-0 items-center justify-between">
          <button
            type="button"
            onClick={() => navigate('/inicio')}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50 cursor-pointer"
          >
            <span className="material-symbols-outlined text-[18px]">arrow_back</span>
            Volver al inicio
          </button>
        </div>

        <section className="grid flex-1 grid-cols-1 items-stretch gap-4 lg:min-h-[480px] lg:grid-cols-2 lg:gap-5">
          <div className="flex min-w-0 flex-col gap-3 rounded-2xl p-1 sm:p-2">
            <header>
              <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl">
                EXÁMENES Y CLASIFICACIÓN
              </h1>
              <p className="mt-1 text-sm font-medium text-slate-600">
                Presenta tu examen diagnóstico o evalúa tu avance por unidad
              </p>
            </header>

            {error && (
              <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700">
                {error}
              </div>
            )}

            {loading || loadingExam ? (
              <div className="flex flex-1 items-center justify-center rounded-2xl border border-slate-100 bg-white p-8 text-sm text-slate-500">
                Cargando exámenes...
              </div>
            ) : (
              <>
                <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div className="mb-2 flex items-center justify-between">
                    <h2 className="text-xs font-bold uppercase tracking-wider text-slate-800 sm:text-sm">
                      Examen Diagnóstico
                    </h2>
                    {latestDiagnostic?.level_assessed && (
                      <span className="rounded-full bg-unal-green-light px-2.5 py-0.5 text-xs font-bold text-unal-green-dark">
                        Último: {latestDiagnostic.level_assessed.code} ({latestDiagnostic.score}%)
                      </span>
                    )}
                  </div>
                  {diagnosticExam ? (
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                      <div className="text-xs text-slate-600">
                        <p className="font-semibold text-slate-800">
                          {formatExamTitle(diagnosticExam)}
                        </p>
                        <p className="mt-0.5">
                          {diagnosticExam.question_count} pregunta(s) · Define tu nivel CEFR inicial
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => startExam(diagnosticExam.id)}
                        className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl bg-unal-navy px-4 py-2 text-xs font-bold text-white shadow-sm transition hover:bg-unal-navy-dark cursor-pointer"
                      >
                        <span className="material-symbols-outlined text-[16px]">quiz</span>
                        {diagnosticExam.latest_result ? 'Volver a presentar' : 'Realizar diagnóstico'}
                      </button>
                    </div>
                  ) : (
                    <p className="text-xs text-slate-500">
                      No hay examen diagnóstico disponible en este momento.
                    </p>
                  )}
                </section>

                <section className="flex-1 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div className="mb-3 flex items-center justify-between">
                    <h2 className="text-xs font-bold uppercase tracking-wider text-slate-800 sm:text-sm">
                      Exámenes por Unidad {currentLevel ? `(${currentLevel.code})` : ''}
                    </h2>
                    <span className="rounded-full bg-blue-50 px-2 py-0.5 text-[10px] font-semibold text-unal-blue">
                      {unitExams.length} disponibles
                    </span>
                  </div>

                  {unitExams.length === 0 ? (
                    <p className="text-xs text-slate-500">
                      {currentLevel
                        ? 'No hay exámenes de unidad configurados para tu nivel actual.'
                        : 'Completa primero tu nivel inicial o examen diagnóstico para ver los exámenes de tu nivel.'}
                    </p>
                  ) : (
                    <div className="flex flex-col gap-2.5">
                      {unitExams.map((exam) => {
                        const latest = exam.latest_result;
                        return (
                          <div
                            key={exam.id}
                            className="flex flex-col gap-2 rounded-xl border border-slate-100 bg-slate-50 p-3 sm:flex-row sm:items-center sm:justify-between"
                          >
                            <div className="min-w-0">
                              <p className="truncate text-sm font-bold text-slate-800">
                                {exam.unit?.title || formatExamTitle(exam)}
                              </p>
                              <p className="text-xs text-slate-500">
                                {exam.question_count} pregunta(s) · Mínimo {exam.passing_score}/{exam.max_score}
                                {latest && (
                                  <span
                                    className={`ml-2 font-bold ${
                                      latest.approved ? 'text-unal-green-dark' : 'text-amber-700'
                                    }`}
                                  >
                                    · {latest.approved ? 'Aprobado' : 'Reprobado'} ({latest.score})
                                  </span>
                                )}
                              </p>
                            </div>
                            <button
                              type="button"
                              onClick={() => startExam(exam.id)}
                              className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl bg-unal-green px-3.5 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-unal-green-dark cursor-pointer"
                            >
                              <span className="material-symbols-outlined text-[16px]">description</span>
                              {latest ? 'Reintentar' : 'Presentar'}
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </section>
              </>
            )}
          </div>

          <div className="flex min-h-[420px] flex-col items-center justify-center rounded-2xl bg-gradient-to-b from-blue-50/80 to-white p-3 text-center sm:p-4">
            <img
              alt="Mascota Búho UNAL con hoodie vino tinto"
              className="h-[min(58vh,500px)] w-full max-w-[460px] object-contain drop-shadow-lg sm:h-[min(62vh,540px)]"
              src={NachoTest}
            />
            <div className="-mt-1 text-center" data-purpose="competency-level">
              <div className="inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-3 py-1 text-[11px] font-bold uppercase tracking-wide text-blue-800">
                <span className="material-symbols-outlined text-[14px] text-blue-600">verified</span>
                <span>Nivel actual</span>
              </div>
              <p className="mt-1.5 text-3xl font-black leading-none tracking-tight text-unal-blue sm:text-4xl">
                {currentLevel ? `LEVEL ${currentLevel.code}` : 'SIN NIVEL'}
              </p>
              <span className="mt-1 block text-[11px] font-extrabold uppercase tracking-widest text-slate-500">
                {currentLevel ? currentLevel.name : 'DIAGNÓSTICO PENDIENTE'}
              </span>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
