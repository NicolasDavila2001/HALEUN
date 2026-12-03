import { useLocation, useNavigate } from 'react-router-dom';
import nachoModelos from '../assets/Nacho_mod.png';

const models = [
  {
    id: 'chatgpt-4o',
    name: 'ChatGPT-4o',
    icon: 'forum',
    iconStyle: 'bg-secondary-container/70 text-on-secondary-container',
    selected: true,
  },
  {
    id: 'claude-3-5',
    name: 'Claude 3.5 Sonnet',
    icon: 'psychology_alt',
    iconStyle: 'bg-tertiary-fixed text-on-tertiary-fixed-variant',
  },
  {
    id: 'gemini-1-5',
    name: 'Gemini 1.5 Pro',
    icon: 'auto_awesome',
    iconStyle: 'bg-surface-container-high text-primary-container',
  },
  {
    id: 'gpt-5',
    name: 'GPT-5 Preview',
    icon: 'neurology',
    iconStyle: 'bg-surface-container-highest text-primary',
  },
];

export default function Modelos() {
  const navigate = useNavigate();
  const location = useLocation();
  const returnTo = ['/lecciones', '/conversacion'].includes(location.state?.returnTo)
    ? location.state.returnTo
    : '/inicio';

  return (
    <main className="w-full min-w-0 flex-1 overflow-x-hidden bg-gradient-to-b from-[#f8fafc] via-[#f0f7ea]/35 to-[#f8fafc] px-3 sm:px-6 py-3 sm:py-5">
      <div className="mx-auto flex h-full min-h-0 w-full max-w-6xl min-w-0 flex-col">
        <nav className="mb-3 flex items-center justify-between" aria-label="Navegación de modelos">
          <button
            type="button"
            onClick={() => navigate('/inicio')}
            className="inline-flex h-11 min-w-32 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-5 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50"
          >
            <span className="material-symbols-outlined text-[20px]">arrow_back</span>
            <span>Regresar</span>
          </button>
          <button
            type="button"
            onClick={() => navigate(returnTo)}
            className="inline-flex h-11 min-w-32 items-center justify-center gap-2 rounded-xl border border-primary bg-primary px-5 text-sm font-bold text-white shadow-sm transition hover:bg-primary-container"
          >
            <span>Continuar</span>
            <span className="material-symbols-outlined text-[20px]">arrow_forward</span>
          </button>
        </nav>

        <h1 className="mb-4 text-xl font-bold tracking-tight text-on-surface sm:text-2xl">
          Selecciona el modelo de IA que deseas usar hoy
        </h1>

        <section className="grid min-w-0 flex-1 grid-cols-1 items-center gap-3 md:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)] md:gap-6">
          <div className="flex min-h-[160px] min-w-0 items-center justify-center md:min-h-0">
            <img
              src={nachoModelos}
              alt="Mascota búho de HALEUN saludando"
              className="h-[160px] w-full max-w-[210px] object-contain mix-blend-multiply md:h-[min(48vh,440px)] md:max-w-[420px]"
            />
          </div>

          <div className="grid min-w-0 grid-cols-1 gap-3 sm:grid-cols-2 sm:gap-4">
            {models.map((model) => (
              <button
                key={model.id}
                type="button"
                aria-pressed={Boolean(model.selected)}
                className={`group flex min-h-[88px] min-w-0 items-center gap-3 rounded-2xl border p-3 text-left transition-all hover:shadow-md sm:min-h-[112px] sm:p-4 ${
                  model.selected
                    ? 'border-unal-green/60 bg-unal-green-light shadow-sm'
                    : 'border-slate-200 bg-white shadow-sm hover:border-unal-green/40'
                }`}
                data-model={model.id}
              >
                <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl shadow-sm transition-transform group-hover:scale-105 sm:h-14 sm:w-14 ${model.iconStyle}`}>
                  <span className="material-symbols-outlined text-[30px]">{model.icon}</span>
                </span>
                <span className="min-w-0 truncate text-sm font-bold tracking-tight text-on-surface sm:text-base">
                  {model.name}
                </span>
              </button>
            ))}
          </div>
        </section>

      </div>
    </main>
  );
}
