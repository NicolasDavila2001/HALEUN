import { useState, useRef, useEffect } from 'react';
import { conversationTurnApi } from '../services/api';

export function useConversation() {
  const [status, setStatus] = useState('idle');
  const [history, setHistory] = useState([]);
  const [learnerText, setLearnerText] = useState('');
  const [tutorText, setTutorText] = useState('');
  const [error, setError] = useState(null);

  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const playerRef = useRef(null);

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

  async function processAudio(audio) {
    setStatus('processing');

    try {
      const result = await conversationTurnApi(
        audio,
        history
      );

      setLearnerText(result.learner_text);
      setTutorText(result.tutor_text);

      setHistory(previous => [
        ...previous,
        {
          role: 'user',
          content: result.learner_text,
        },
        {
          role: 'assistant',
          content: result.tutor_text,
        },
      ]);

      const player = new Audio(
        `data:audio/wav;base64,${result.tutor_audio}`
      );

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

    } catch (err) {
      setError(err.message);
      setStatus('idle');
    }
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

  return {
    status,
    history,
    learnerText,
    tutorText,
    error,
    toggleRecording,
  };
}
