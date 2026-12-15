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
      setError(err.message);
      setStatus('idle');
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
    setError(null);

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
      setError(err.message);
      setStatus('idle');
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
      setError(err.message);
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
