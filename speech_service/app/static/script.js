
const $ = (id) => document.getElementById(id);

let mediaRecorder;
let mediaStream;
let audioChunks = [];
let recordedBlob;
let recordingUrl;

const voices = {
    en: [
        { id: "af_heart", name: "Heart (Female)" },
        { id: "am_michael", name: "Michael (Male)" }
    ],
    es: [
        { id: "ef_dora", name: "Dora (Female)" },
        { id: "em_alex", name: "Alex (Male)" }
    ]
};

// Health check

async function checkHealth() {
    const status = $("service-status");

    try {
        const response = await fetch("/health");

        if (!response.ok) {
            throw new Error("Health check failed");
        }

        status.textContent = "Service online";
        status.className = "success";
    } catch (error) {
        status.textContent = "Service unavailable";
        status.className = "error";
    }
}

// Microphone recording

async function startRecording() {
    try {
        mediaStream = await navigator.mediaDevices.getUserMedia({
            audio: true
        });

        audioChunks = [];
        recordedBlob = null;

        mediaRecorder = new MediaRecorder(mediaStream);

        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        };

        mediaRecorder.onstop = () => {
            recordedBlob = new Blob(audioChunks, {
                type: mediaRecorder.mimeType
            });

            if (recordingUrl) {
                URL.revokeObjectURL(recordingUrl);
            }

            recordingUrl = URL.createObjectURL(recordedBlob);

            const audioPlayer = $("recorded-audio");

            audioPlayer.src = recordingUrl;
            audioPlayer.hidden = false;

            mediaStream.getTracks().forEach(track => track.stop());

            $("record-button").disabled = false;
            $("stop-button").disabled = true;

            transcribeAudio(recordedBlob);
        };

        mediaRecorder.start();

        $("record-button").disabled = true;
        $("stop-button").disabled = false;
        $("stt-status").textContent = "Recording...";
    } catch (error) {
        mediaStream?.getTracks().forEach(track => track.stop());

        $("record-button").disabled = false;
        $("stop-button").disabled = true;

        $("stt-status").textContent =
            `Recording failed: ${error.message}`;
    }
}

function stopRecording() {
    if (mediaRecorder?.state === "recording") {
        mediaRecorder.stop();
        $("stop-button").disabled = true;
    }
}

// Voice selection

function updateVoices() {
    const language = $("tts-language").value;
    const voiceSelect = $("tts-voice");

    voiceSelect.replaceChildren();

    voices[language].forEach(voice => {
        const option = document.createElement("option");

        option.value = voice.id;
        option.textContent = voice.name;

        voiceSelect.appendChild(option);
    });
}

// Event listeners

$("record-button").addEventListener("click", startRecording);
$("stop-button").addEventListener("click", stopRecording);
$("tts-language").addEventListener("change", updateVoices);

$("synthesize-button").addEventListener("click", () => {
    $("tts-status").textContent =
        "TTS engine not connected yet.";
});

// Initialization

updateVoices();
checkHealth();

async function transcribeAudio(blob) {
    const apiKey = $("api-key").value.trim();

    if (!apiKey) {
        $("stt-status").textContent = "Enter your API key.";
        return;
    }

    if (!blob || blob.size === 0) {
        $("stt-status").textContent = "No audio recorded.";
        return;
    }

    const language = $("stt-language").value;

    const extension = blob.type.includes("mp4")
        ? "mp4"
        : blob.type.includes("ogg")
            ? "ogg"
            : "webm";

    const formData = new FormData();

    formData.append("audio", blob, `recording.${extension}`);
    formData.append("language", language);

    $("record-button").disabled = true;
    $("transcription").value = "";
    $("stt-status").className = "status";
    $("stt-status").textContent = "Transcribing audio...";

    const start = performance.now();

    try {
        const response = await fetch("/v1/transcriptions", {
            method: "POST",
            headers: {
                "X-API-Key": apiKey
            },
            body: formData
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({}));

            throw new Error(
                typeof error.detail === "string"
                    ? error.detail
                    : `HTTP ${response.status}`
            );
        }

        const result = await response.json();

        const totalTime = (
            (performance.now() - start) / 1000
        ).toFixed(3);

        $("transcription").value = result.text;

        $("stt-status").textContent =
            `Language: ${result.language} | ` +
            `Audio: ${result.audio_duration}s | ` +
            `Inference: ${result.inference_time}s | ` +
            `Total: ${totalTime}s`;

        $("stt-status").className = "status success";

        console.log("Transcription result:", result);

    } catch (error) {
        $("stt-status").textContent = error.message;
        $("stt-status").className = "status error";

    } finally {
        $("record-button").disabled = false;
    }
}