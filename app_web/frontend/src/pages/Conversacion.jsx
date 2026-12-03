import { useNavigate } from 'react-router-dom';
import { useConversation } from '../hooks/useConversation';
import NachoHabla from '../assets/Nacho_Habla.png';

export default function Conversacion() {
  const navigate = useNavigate();
  const { status, learnerText, tutorText, error, toggleRecording } = useConversation();

  return (
    <main className="flex min-h-0 flex-1 flex-col bg-background px-3 py-3 sm:px-6 sm:py-4">
      <nav className="mb-2 flex w-full shrink-0 items-center justify-between" aria-label="Navegación de conversación">
        <button type="button" onClick={() => navigate('/modelos', { state: { returnTo: '/conversacion' } })} className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-bold text-white shadow-sm transition hover:bg-primary-container">

          <span className="material-symbols-outlined text-[18px]">arrow_back</span>
          Volver a modelos

        </button>
        <button type="button" onClick={() => navigate('/inicio')} className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-bold text-primary shadow-sm transition hover:bg-slate-50" >
          <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
            Inicio
        </button>
      </nav>

      <section className="mx-auto grid min-h-0 w-full max-w-6xl flex-1 grid-cols-1 items-center gap-3 md:grid-cols-2 md:gap-6">
        <div className="flex min-h-[180px] items-center justify-center md:min-h-0">
          <img
            alt="Mascota búho de HALEUN"
            className="h-[min(45vh,420px)] w-full max-w-[380px] object-contain drop-shadow-sm md:h-[min(68vh,560px)] md:max-w-[480px]"
            src={NachoHabla}
          />
        </div>

        <section className="flex min-w-0 flex-col items-center justify-center gap-3" aria-label="Práctica de conversación">
          <div className="flex min-h-20 w-full items-center justify-center rounded-2xl border border-neutral-200/80 bg-white/95 p-4 text-center text-sm text-slate-700 shadow-sm">
            {tutorText || 'Press the microphone to start speaking.'}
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
            disabled={status === 'processing' || status === 'speaking'}
          >
            <svg className="h-6 w-6 fill-current" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z" />
              <path d="M17 11a5 5 0 01-10 0H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z" />
            </svg>
          </button>

          <div className="text-center text-xs text-slate-600">
            <p>Status: {status}</p>
            {learnerText && <p className="mt-1">You: {learnerText}</p>}
            {error && <p className="mt-1 text-red-600">{error}</p>}
          </div>
        </section>
      </section>
    </main>
  );
}
