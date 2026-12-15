import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import NachoTema from '../assets/Nacho_tema.png';
import { getInterestCategoriesApi } from '../services/api';

export default function Categorias() {
  const navigate = useNavigate();
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;

    async function loadCategories() {
      setLoading(true);
      setError(null);
      try {
        const data = await getInterestCategoriesApi();
        if (!cancelled) {
          setCategories(data);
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

    loadCategories();

    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  function startConversation(category) {
    navigate('/conversacion', {
      state: {
        mode: 'free',
        interestCategoryId: category.id,
        category,
      },
    });
  }

  return (
    <main className="flex min-h-0 flex-1 flex-col bg-background px-3 py-3 sm:px-6 sm:py-4">
      <nav className="mb-3 flex w-full shrink-0 items-center justify-between" aria-label="Navegación de categorías">
        <button
          type="button"
          onClick={() => navigate('/modelos', { state: { returnTo: '/categorias' } })}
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
      </nav>

      <header className="mx-auto w-full max-w-6xl">
        <h1 className="font-display text-2xl font-bold tracking-tight text-unal-navy sm:text-3xl">
          Elige un tema para conversar
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Practica inglés libremente con vocabulario relacionado con tus intereses.
        </p>
      </header>

      <section className="mx-auto mt-4 grid min-h-0 w-full max-w-6xl flex-1 grid-cols-1 gap-4 overflow-y-auto md:grid-cols-[minmax(0,1fr)_minmax(280px,0.8fr)]">
        <div className="min-w-0 overflow-y-auto pr-1">
          {loading && (
            <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white py-16 text-sm font-semibold text-slate-500">
              <span className="material-symbols-outlined mr-2 animate-spin">progress_activity</span>
              Cargando categorías...
            </div>
          )}

          {!loading && error && (
            <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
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

          {!loading && !error && categories.length === 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm">
              <span className="material-symbols-outlined text-4xl text-slate-300">interests</span>
              <p className="mt-2 text-sm font-semibold text-slate-600">
                Aún no hay categorías disponibles para tu nivel.
              </p>
            </div>
          )}

          {!loading && !error && categories.length > 0 && (
            <div className="grid grid-cols-2 gap-3">
              {categories.map((category) => (
                <button
                  key={category.id}
                  type="button"
                  onClick={() => startConversation(category)}
                  className="group flex min-h-40 flex-col justify-between rounded-2xl border border-slate-200 bg-white p-4 text-left shadow-sm transition-all hover:-translate-y-0.5 hover:border-unal-green/50 hover:shadow-md"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-unal-green/10 text-unal-green transition group-hover:bg-unal-green group-hover:text-white">
                        <span className="material-symbols-outlined text-[24px]">forum</span>
                      </span>
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wide text-slate-500">
                        {category.language_code}
                      </span>
                    </div>
                    <h2 className="mt-3 font-display text-lg font-bold text-unal-navy">
                      {category.name}
                    </h2>
                    <p className="mt-1 text-xs text-slate-500">{category.description}</p>
                  </div>

                  <div className="mt-3">
                    {category.target_vocabulary?.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {category.target_vocabulary.slice(0, 4).map((item) => (
                          <span
                            key={item.id}
                            className="rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-semibold text-slate-600"
                          >
                            {item.word}
                          </span>
                        ))}
                      </div>
                    )}
                    <span className="mt-3 inline-flex items-center gap-1 text-xs font-bold text-unal-green">
                      Conversar
                      <span className="material-symbols-outlined text-[15px] transition-transform group-hover:translate-x-0.5">
                        arrow_forward
                      </span>
                    </span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="hidden min-h-[360px] items-center justify-center md:flex">
          <img
            src={NachoTema}
            alt="Mascota búho de HALEUN"
            className="h-[min(65vh,520px)] w-full max-w-[420px] object-contain mix-blend-multiply"
          />
        </div>
      </section>
    </main>
  );
}
