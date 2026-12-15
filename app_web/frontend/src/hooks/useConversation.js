import { useEffect, useRef, useState } from 'react';
import {
  conversationTurnApi,
  finishConversationApi,
  startConversationApi,
} from '../services/api';

export function useConversation({
  mode,
  lessonId,
  interestCategoryId,
} = {}) {
  const [status, setStatus] = useState('idle');
  const [history, setHistory] = useState([]);
  const [session, setSession] = useState(null);
  const [finishedResult, setFinishedResult] = useState(null);
  const [finishing, setFinishing] = useState(false);
  const [learnerText, setLearnerText] = useState('');
  const [tutorText, setTutorText] = useState('');
  const [error, setError] = useState(null);

  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const playerRef = useRef(null);
  const sessionIdRef = useRef(null);
  const processingRef = useRef(false);
  const requestingMicrophoneRef = useRef(false);

  function conversationErrorMessage(error) {
    if (error?.name === 'NotAllowedError' || error?.name === 'SecurityError') {
      return 'No se pudo acceder al micrófono. Revisa los permisos del navegador.';
    }

    if (error?.name === 'NotFoundError') {
      return 'No se encontró un micrófono disponible.';
    }

    if (error?.status === 400) {
      if (error.message?.includes('No speech detected')) {
        return 'No se detectó voz. Intenta hablar un poco más cerca del micrófono.';
      }
      if (error.message?.includes('Only English and Spanish')) {
        return 'Solo se admite audio en inglés o español.';
      }
      if (error.message?.includes('already finalizó')) {
        return 'Esta conversación ya finalizó. Inicia una nueva para continuar.';
      }
      return error.message || 'El audio no pudo procesarse.';
    }

    if (error?.status === 413) {
      return 'El audio es demasiado grande. Intenta una grabación más corta.';
    }

    if (error?.status === 502) {
      return 'El servicio de IA no está disponible. Intenta nuevamente en unos segundos.';
    }

    if (error?.status === 504) {
      return 'La respuesta tardó demasiado. Intenta nuevamente.';
    }

    if (error?.message === 'Audio playback failed') {
      return 'La respuesta se generó, pero no se pudo reproducir el audio.';
    }

    return error?.message || 'No se pudo procesar la conversación.';
  }

  function releaseMicrophone() {
    streamRef.current?.getTracks().forEach(
      track => track.stop()
    );

    streamRef.current = null;
  }

  useEffect(() => {
    return () => {
      if (recorderRef.current) {
        recorderRef.current.onstop = null;
      }

      releaseMicrophone();
      playerRef.current?.pause();
    };
  }, []);

  async function ensureSession() {
    if (sessionIdRef.current) {
      return sessionIdRef.current;
    }

    if (!mode) {
      throw new Error('No se indicó el modo de conversación.');
    }

    if (mode === 'lesson' && !lessonId) {
      throw new Error('Selecciona una lección antes de conversar.');
    }

    if (mode === 'free' && !interestCategoryId) {
      throw new Error('Selecciona una categoría antes de conversar.');
    }

    const started = await startConversationApi({
      mode,
      lessonId,
      interestCategoryId,
    });

    sessionIdRef.current = started.session_id;
    setSession(started);
    return started.session_id;
  }

  async function processAudio(audio) {
    if (processingRef.current) return;
    processingRef.current = true;
    setStatus('processing');
    setError(null);

    try {
      const sessionId = await ensureSession();
      const result = await conversationTurnApi(
        sessionId,
        audio,
      );

      setLearnerText(result.learner_text);
      setTutorText(result.tutor_text);

      const audioSrc = `data:audio/wav;base64,${result.tutor_audio}`;

      setHistory(previous => [
        ...previous,
        {
          role: 'user',
          content: result.learner_text,
        },
        {
          role: 'assistant',
          content: result.tutor_text,
          audioSrc,
        },
      ]);

      await playTutorAudio(audioSrc);

    } catch (err) {
      setError(conversationErrorMessage(err));
      setStatus('idle');
    } finally {
      processingRef.current = false;
    }
  }

  async function playTutorAudio(audioSrc) {
    if (!audioSrc) return;

    playerRef.current?.pause();
    const player = new Audio(audioSrc);
    playerRef.current = player;

    player.onended = () => {
      setStatus('idle');
    };

    player.onerror = () => {
      setError('Audio playback failed');
      setStatus('idle');
    };

    setStatus('speaking');
    await player.play();
  }

  async function startRecording() {
    if (requestingMicrophoneRef.current || status !== 'idle') return;

    requestingMicrophoneRef.current = true;
    setError(null);
    setStatus('requesting');

    try {
      const stream =
        await navigator.mediaDevices.getUserMedia({
          audio: {
            echoCancellation: true,
            noiseSuppression: true,
          },
        });

      streamRef.current = stream;
      chunksRef.current = [];

      const recorder = new MediaRecorder(stream);

      recorderRef.current = recorder;

      recorder.ondataavailable = event => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        const audio = new Blob(
          chunksRef.current,
          { type: recorder.mimeType }
        );

        releaseMicrophone();

        await processAudio(audio);
      };

      recorder.start();

      setStatus('recording');

    } catch (err) {
      releaseMicrophone();
      setError(conversationErrorMessage(err));
      setStatus('idle');
    } finally {
      requestingMicrophoneRef.current = false;
    }
  }

  function stopRecording() {
    if (recorderRef.current?.state === 'recording') {
      setStatus('processing');
      recorderRef.current.stop();
    }
  }

  function toggleRecording() {
    if (status === 'idle') {
      startRecording();
    } else if (status === 'recording') {
      stopRecording();
    }
  }

  async function finishConversation() {
    if (!sessionIdRef.current || status === 'finished') {
      return null;
    }

    playerRef.current?.pause();
    setError(null);
    setFinishing(true);

    try {
      const result = await finishConversationApi(sessionIdRef.current);
      setSession(result);
      setFinishedResult(result);
      setStatus('finished');
      return result;
    } catch (err) {
      setError(conversationErrorMessage(err));
      setStatus('idle');
      return null;
    } finally {
      setFinishing(false);
    }
  }

  return {
    status,
    history,
    session,
    finishedResult,
    finishing,
    learnerText,
    tutorText,
    error,
    toggleRecording,
    playTutorAudio,
    finishConversation,
  };
}
