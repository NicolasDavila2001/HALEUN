import { useState } from 'react';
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
  const [selectedModel, setSelectedModel] = useState(models[0].id);
  const [apiKey, setApiKey] = useState('');
  const returnTo = ['/lecciones', '/categorias'].includes(location.state?.returnTo)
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

          <div className="flex min-w-0 flex-col gap-4">
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <label htmlFor="ai-model" className="mb-2 block text-sm font-bold text-unal-navy">
                Modelo de inteligencia artificial
              </label>
              <select
                id="ai-model"
                value={selectedModel}
                onChange={(event) => setSelectedModel(event.target.value)}
                className="w-full rounded-xl border-slate-300 bg-white px-4 py-3 text-sm font-semibold text-slate-700 focus:border-unal-green focus:ring-unal-green"
              >
                {models.map((model) => <option key={model.id} value={model.id}>{model.name}</option>)}
              </select>
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <label htmlFor="ai-api-key" className="mb-2 block text-sm font-bold text-unal-navy">
                API key <span className="font-medium text-slate-500">(opcional)</span>
              </label>
              <input
                id="ai-api-key"
                type="password"
                autoComplete="off"
                value={apiKey}
                onChange={(event) => setApiKey(event.target.value)}
                placeholder="Ingresa tu API key si deseas usar una propia"
                className="w-full rounded-xl border-slate-300 px-4 py-3 text-sm text-slate-700 placeholder:text-slate-400 focus:border-unal-green focus:ring-unal-green"
              />
              <p className="mt-2 text-xs text-slate-500">Puedes dejar este campo vacío para continuar con la configuración disponible.</p>
            </section>
          </div>
        </section>

      </div>
    </main>
  );
}
