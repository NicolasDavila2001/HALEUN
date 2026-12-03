import { useNavigate } from 'react-router-dom';
import NachoTest from '../assets/Nacho_test.png';

const skills = [
  { name: 'Grammar', score: 82, color: 'bg-unal-blue' },
  { name: 'Vocab', score: 88, color: 'bg-unal-blue' },
  { name: 'Speaking', score: 85, color: 'bg-blue-600' },
  { name: 'Listening', score: 80, color: 'bg-unal-blue' },
];

export default function Examen() {
  const navigate = useNavigate();

  return (
    <main className="flex min-h-0 flex-1 flex-col overflow-y-auto bg-background px-3 py-3 sm:px-6 sm:py-4">
      <div className="flex w-full flex-1 flex-col">
        <div className="mb-3 flex shrink-0 items-center">
          <button
            type="button"
            onClick={() => navigate('/inicio')}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50"
          >
            <span className="material-symbols-outlined text-[18px]">arrow_back</span>
            Volver al inicio
          </button>
        </div>

        <section className="grid flex-1 grid-cols-1 items-stretch gap-4 lg:min-h-[480px] lg:grid-cols-2 lg:gap-5">
          <div className="flex min-w-0 flex-col gap-3 rounded-2xl p-1 sm:p-2">
            <header>
              <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl">EXAM RESULTS</h1>
              <p className="mt-1 text-sm font-medium text-slate-600">Prueba de Clasificación de Idiomas</p>
            </header>

            <section className="rounded-2xl border border-slate-100 bg-slate-50 p-3 sm:p-4" data-purpose="overall-progress-bar">
              <div className="mb-2 flex items-center justify-between gap-3 text-xs font-bold text-slate-700">
                <span className="uppercase tracking-wide text-slate-500">Progreso hacia B2</span>
                <span className="shrink-0 text-unal-blue">85% global</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-slate-200">
                <div className="h-full w-[85%] rounded-full bg-gradient-to-r from-unal-blue to-blue-500 transition-all duration-500" />
              </div>
            </section>

            <section className="flex-1 rounded-2xl border border-slate-100 bg-white p-3 shadow-sm sm:p-4" data-purpose="skills-breakdown">
              <div className="mb-2 flex items-center justify-between gap-2">
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-800 sm:text-sm">Desglose de competencias</h2>
                <span className="shrink-0 rounded-full bg-blue-50 px-2 py-0.5 text-[10px] font-semibold text-unal-blue">4 áreas</span>
              </div>
              <div className="flex flex-col gap-2">
                {skills.map((skill) => (
                  <div key={skill.name} className="flex items-center gap-3 rounded-xl border border-slate-100 bg-slate-50 px-3 py-2">
                    <span className="w-20 shrink-0 truncate text-[10px] font-medium text-slate-500 sm:w-24 sm:text-xs">{skill.name}</span>
                    <div className="h-1.5 min-w-0 flex-1 overflow-hidden rounded-full bg-slate-200">
                      <div className={`h-full rounded-full ${skill.color}`} style={{ width: `${skill.score}%` }} />
                    </div>
                    <span className="w-10 shrink-0 text-right text-xs font-black text-slate-800 sm:text-sm">{skill.score}%</span>
                  </div>
                ))}
              </div>
            </section>

            <button
              type="button"
              className="flex w-full shrink-0 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-unal-blue via-[#12497d] to-unal-blue px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-white shadow-md transition-all hover:from-blue-900 hover:to-blue-800 active:scale-[0.98]"
            >
              <span className="material-symbols-outlined text-[17px] text-emerald-400">description</span>
              <span>Realizar examen</span>
            </button>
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
                <span>Nivel alcanzado</span>
              </div>
              <p className="mt-1.5 text-3xl font-black leading-none tracking-tight text-unal-blue sm:text-4xl">LEVEL B1</p>
              <span className="mt-1 block text-[11px] font-extrabold uppercase tracking-widest text-slate-500">ACHIEVED</span>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
