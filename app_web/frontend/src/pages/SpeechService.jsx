import { useCallback, useEffect, useState } from 'react';
import {
  downloadSpeechModelsApi,
  getSpeechCapabilitiesApi,
  getSpeechConfigurationApi,
  getSpeechModelsApi,
  getSpeechStatusApi,
  updateSpeechConfigurationApi,
} from '../services/api';

const initialConfiguration = {
  version: 1,
  stt: { model: '', device: 'auto' },
  tts: { model: 'hexgrad/Kokoro-82M', device: 'cpu' },
};

export default function SpeechService() {
  const [configuration, setConfiguration] = useState(initialConfiguration);
  const [status, setStatus] = useState(null);
  const [models, setModels] = useState([]);
  const [capabilities, setCapabilities] = useState(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(true);

  const load = useCallback(async () => {
    setBusy(true);
    setError('');
    try {
      const [nextConfiguration, nextStatus, nextModels, nextCapabilities] = await Promise.all([
        getSpeechConfigurationApi(),
        getSpeechStatusApi(),
        getSpeechModelsApi(),
        getSpeechCapabilitiesApi(),
      ]);
      setConfiguration(nextConfiguration);
      setStatus(nextStatus);
      setModels(nextModels.models || []);
      setCapabilities(nextCapabilities);
    } catch (loadError) {
      setError(loadError.message);
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const save = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const result = await updateSpeechConfigurationApi(configuration);
      setConfiguration(result.configuration);
      setMessage('Configuración guardada y STT aplicado correctamente.');
      await load();
    } catch (saveError) {
      setError(saveError.message);
      setBusy(false);
    }
  };

  const download = async (model) => {
    setError('');
    setMessage('');
    try {
      const result = await downloadSpeechModelsApi([model]);
      setMessage(`Descarga iniciada: ${result.id}`);
    } catch (downloadError) {
      setError(downloadError.message);
    }
  };

  return (
    <main className="flex-1 bg-gradient-to-b from-[#f8fafc] via-[#f0f7ea]/35 to-[#f8fafc] px-4 py-6 sm:px-8">
      <div className="mx-auto max-w-6xl">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wider text-unal-green">Administración</p>
            <h1 className="text-2xl font-bold text-unal-navy">Speech service</h1>
            <p className="mt-1 text-sm text-slate-500">Configura el motor de voz persistente entre despliegues.</p>
          </div>
          <button type="button" onClick={load} className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-unal-navy shadow-sm hover:bg-slate-50">
            Actualizar estado
          </button>
        </div>

        {message && <p className="mb-4 rounded-xl bg-emerald-50 p-3 text-sm font-semibold text-emerald-700">{message}</p>}
        {error && <p className="mb-4 rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">{error}</p>}

        <div className="grid gap-5 lg:grid-cols-2">
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="mb-4 text-lg font-bold text-unal-navy">Estado activo</h2>
            <dl className="grid grid-cols-2 gap-3 text-sm">
              <div><dt className="text-slate-500">Servicio</dt><dd className="font-bold text-emerald-700">{status?.status || 'Sin conexión'}</dd></div>
              <div><dt className="text-slate-500">STT listo</dt><dd className="font-bold">{String(status?.stt?.ready ?? false)}</dd></div>
              <div><dt className="text-slate-500">Modelo STT</dt><dd className="font-bold">{status?.stt?.model || 'Ninguno'}</dd></div>
              <div><dt className="text-slate-500">Dispositivo</dt><dd className="font-bold">{status?.stt?.active_device || 'Ninguno'}</dd></div>
              <div><dt className="text-slate-500">CUDA</dt><dd className="font-bold">{String(capabilities?.cuda_available ?? false)}</dd></div>
              <div><dt className="text-slate-500">TTS cargado</dt><dd className="font-bold">{String(status?.tts?.ready ?? false)}</dd></div>
            </dl>
          </section>

          <form onSubmit={save} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="mb-4 text-lg font-bold text-unal-navy">Configuración deseada</h2>
            <label className="mb-3 block text-sm font-semibold text-slate-700">
              Modelo STT
              <select
                value={configuration.stt.model}
                onChange={(event) => setConfiguration({ ...configuration, stt: { ...configuration.stt, model: event.target.value } })}
                className="mt-1 w-full rounded-lg border-slate-300"
                required
              >
                <option value="">Selecciona un modelo</option>
                {models.map((model) => <option key={model.id} value={model.id}>{model.id}{model.downloaded ? ' (descargado)' : ''}</option>)}
              </select>
            </label>
            <label className="mb-4 block text-sm font-semibold text-slate-700">
              Dispositivo STT
              <select
                value={configuration.stt.device}
                onChange={(event) => setConfiguration({ ...configuration, stt: { ...configuration.stt, device: event.target.value } })}
                className="mt-1 w-full rounded-lg border-slate-300"
              >
                <option value="auto">Auto</option><option value="cpu">CPU</option><option value="cuda">CUDA</option>
              </select>
            </label>
            <button disabled={busy} className="w-full rounded-xl bg-unal-green px-4 py-3 font-bold text-white hover:bg-emerald-700 disabled:opacity-50">
              {busy ? 'Procesando...' : 'Guardar y aplicar STT'}
            </button>
            <p className="mt-3 text-xs text-slate-500">Los cambios de TTS se conservan en la configuración, pero requieren reiniciar el servicio en esta primera versión.</p>
          </form>
        </div>

        <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-lg font-bold text-unal-navy">Modelos STT</h2>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {models.map((model) => (
              <div key={model.id} className="flex items-center justify-between rounded-xl border border-slate-200 p-3 text-sm">
                <span className="font-semibold">{model.id}</span>
                {model.downloaded ? <span className="text-xs font-bold text-emerald-700">Disponible</span> : <button type="button" onClick={() => download(model.id)} className="text-xs font-bold text-unal-green hover:underline">Descargar</button>}
              </div>
            ))}
          </div>
        </section>
      </div>
    </main>
  );
}
