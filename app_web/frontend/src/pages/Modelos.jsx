import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import nachoModelos from '../assets/Nacho_mod.png';
import { getAIModelsApi, selectAIModelApi } from '../services/api';

const providerStyles = {
  'kilo-gateway': { icon: 'bolt', iconStyle: 'bg-unal-navy/10 text-unal-navy' },
  'google-gemini': { icon: 'auto_awesome', iconStyle: 'bg-unal-green/15 text-unal-green' },
};

export default function Modelos() {
  const navigate = useNavigate();
  const location = useLocation();
  const [models, setModels] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState(null);
  const [error, setError] = useState('');
  const returnTo = ['/lecciones', '/categorias'].includes(location.state?.returnTo)
    ? location.state.returnTo : '/inicio';

  useEffect(() => {
    getAIModelsApi()
      .then((data) => {
        setModels(data.models || []);
        setSelectedId(data.selected_model_id);
      })
      .catch((loadError) => setError(loadError.message))
      .finally(() => setLoading(false));
  }, []);

  const selectModel = async (model) => {
    if (!model.available || model.id === selectedId) return;
    setSavingId(model.id);
    setError('');
    try {
      const data = await selectAIModelApi(model.id);
      setSelectedId(data.selected_model_id);
      setModels((current) => current.map((item) => ({
        ...item,
        selected: item.id === data.selected_model_id,
      })));
    } catch (selectionError) {
      setError(selectionError.message);
    } finally {
      setSavingId(null);
    }
  };

  return (
    <main className="w-full min-w-0 flex-1 overflow-x-hidden bg-gradient-to-b from-[#f8fafc] via-[#f0f7ea]/35 to-[#f8fafc] px-3 py-3 sm:px-6 sm:py-5">
      <div className="mx-auto flex h-full min-h-0 w-full max-w-6xl min-w-0 flex-col">
        <nav className="mb-3 flex items-center justify-between" aria-label="Navegación de modelos">
          <button type="button" onClick={() => navigate('/inicio')} className="inline-flex h-11 min-w-32 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-5 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50">
            <span className="material-symbols-outlined text-[20px]">arrow_back</span><span>Regresar</span>
          </button>
          <button type="button" onClick={() => navigate(returnTo)} className="inline-flex h-11 min-w-32 items-center justify-center gap-2 rounded-xl border border-primary bg-primary px-5 text-sm font-bold text-white shadow-sm transition hover:bg-primary-container">
            <span>Continuar</span><span className="material-symbols-outlined text-[20px]">arrow_forward</span>
          </button>
        </nav>
        <h1 className="mb-1 text-xl font-bold tracking-tight text-on-surface sm:text-2xl">Selecciona el modelo de IA</h1>
        <p className="mb-4 text-sm text-slate-500">Tu selección se guardará para las próximas conversaciones.</p>
        {error && <p className="mb-4 rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">{error}</p>}
        <section className="grid min-w-0 flex-1 grid-cols-1 items-center gap-3 md:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)] md:gap-6">
          <div className="flex min-h-[160px] min-w-0 items-center justify-center md:min-h-0">
            <img src={nachoModelos} alt="Mascota búho de HALEUN saludando" className="h-[160px] w-full max-w-[210px] object-contain mix-blend-multiply md:h-[min(48vh,440px)] md:max-w-[420px]" />
          </div>
          <div className="grid min-w-0 grid-cols-1 gap-3 sm:grid-cols-2 sm:gap-4">
            {loading && <p className="text-sm text-slate-500">Cargando modelos...</p>}
            {!loading && models.map((model) => {
              const style = providerStyles[model.provider.slug] || providerStyles['kilo-gateway'];
              const isSelected = model.id === selectedId;
              return (
                <button key={model.id} type="button" disabled={!model.available || savingId !== null} onClick={() => selectModel(model)} aria-pressed={isSelected} className={`group flex min-h-[112px] min-w-0 items-center gap-3 rounded-2xl border p-3 text-left transition-all sm:p-4 ${isSelected ? 'border-unal-green/60 bg-unal-green-light shadow-sm' : 'border-slate-200 bg-white shadow-sm hover:border-unal-green/40'} disabled:cursor-not-allowed disabled:opacity-60`}>
                  <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl shadow-sm sm:h-14 sm:w-14 ${style.iconStyle}`}><span className="material-symbols-outlined text-[30px]">{style.icon}</span></span>
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-bold tracking-tight text-on-surface sm:text-base">{model.name}</span>
                    <span className="mt-1 block truncate text-xs text-slate-500">{model.provider.name}</span>
                    <span className="mt-1 block text-[11px] font-semibold">{isSelected ? 'Seleccionado' : model.available ? 'Disponible' : 'No configurado'}</span>
                  </span>
                </button>
              );
            })}
          </div>
        </section>
      </div>
    </main>
  );
}
