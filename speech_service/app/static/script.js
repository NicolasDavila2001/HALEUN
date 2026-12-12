
const $ = (id) => document.getElementById(id);

let mediaRecorder;
let mediaStream;
let audioChunks = [];
let recordedBlob;
let recordingUrl;
let generatedAudioUrl;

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

async function synthesizeSpeech() {

    const apiKey = $("api-key").value.trim();
    const text = $("tts-text").value.trim();

    if (!apiKey) {
        $("tts-status").textContent = "Enter your API key.";
        return;
    }

    if (!text) {
        $("tts-status").textContent = "Enter some text.";
        return;
    }

    const payload = {
        text: text,
        language: $("tts-language").value,
        voice: $("tts-voice").value,
        speed: Number($("tts-speed").value)
    };

    $("synthesize-button").disabled = true;
    $("tts-status").className = "status";
    $("tts-status").textContent = "Generating speech...";

    const start = performance.now();

    try {

        const response = await fetch("/v1/syntheses", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-API-Key": apiKey
            },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {

            const error = await response.json().catch(() => ({}));

            throw new Error(
                typeof error.detail === "string"
                    ? error.detail
                    : `HTTP ${response.status}`
            );
        }

        const inferenceTime = response.headers.get(
            "X-Inference-Time"
        );

        const audioDuration = response.headers.get(
            "X-Audio-Duration"
        );

        const blob = await response.blob();

        const totalTime = (
            (performance.now() - start) / 1000
        ).toFixed(3);

        const audioPlayer = $("generated-audio");

        audioPlayer.pause();

        if (generatedAudioUrl) {
            URL.revokeObjectURL(generatedAudioUrl);
        }

        generatedAudioUrl = URL.createObjectURL(blob);

        audioPlayer.src = generatedAudioUrl;
        audioPlayer.hidden = false;

        $("tts-status").textContent =
            `Audio: ${audioDuration}s | ` +
            `Inference: ${inferenceTime}s | ` +
            `Total: ${totalTime}s`;

        $("tts-status").className = "status success";

        audioPlayer.play().catch(() => {
            // Manual playback remains available
            // if the browser blocks autoplay.
        });

    } catch (error) {

        $("tts-status").textContent = error.message;
        $("tts-status").className = "status error";

    } finally {

        $("synthesize-button").disabled = false;
    }
}

// Event listeners

$("record-button").addEventListener("click", startRecording);
$("stop-button").addEventListener("click", stopRecording);
$("tts-language").addEventListener("change", updateVoices);

$("synthesize-button").addEventListener(
    "click",
    synthesizeSpeech
);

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


async function modelRequest(path, options = {}) {

    const apiKey = $("api-key").value.trim();

    if (!apiKey) {
        throw new Error("Enter your API key first.");
    }

    const response = await fetch(path, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            "X-API-Key": apiKey,
            ...options.headers
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : `HTTP ${response.status}`
        );
    }

    return data;
}


function showConfiguration(config) {

    if (!config.ready) {
        $("model-status").textContent =
            "No active model";

        return;
    }

    $("active-model").value = config.model;
    $("stt-device").value = config.requested_device;

    $("model-status").textContent =
        `Model: ${config.model} | ` +
        `Device: ${config.active_device} | ` +
        `Compute: ${config.compute_type}` +
        (config.fallback_used ? " | CPU fallback" : "");
}


async function refreshModels() {

    try {

        const [catalog, capabilities, config] =
            await Promise.all([
                modelRequest("/v1/stt/models"),
                modelRequest("/v1/stt/capabilities"),
                modelRequest("/v1/stt/configuration")
            ]);

        $("hardware-status").textContent =
            `CPU: available | CUDA: ${
                capabilities.cuda_available
                    ? `${capabilities.cuda_device_count} device(s)`
                    : "unavailable"
            }`;

        const container = $("model-catalog");
        const activeSelect = $("active-model");

        container.replaceChildren();
        activeSelect.replaceChildren();

        for (const model of catalog.models) {

            const row = document.createElement("div");

            const checkbox = document.createElement("input");

            checkbox.type = "checkbox";
            checkbox.value = model.id;
            checkbox.disabled = model.downloaded;

            const label = document.createElement("label");

            label.append(
                checkbox,
                ` ${model.id} — ${
                    model.downloaded
                        ? "Downloaded"
                        : "Not installed"
                }`
            );

            row.appendChild(label);
            container.appendChild(row);

            if (model.downloaded) {

                const option = document.createElement("option");

                option.value = model.id;
                option.textContent = model.id;

                activeSelect.appendChild(option);
            }
        }

        $("activate-model").disabled =
            activeSelect.options.length === 0;

        showConfiguration(config);

    } catch (error) {

        $("model-status").textContent = error.message;
    }
}


async function downloadSelectedModels() {

    const models = Array.from(
        document.querySelectorAll(
            "#model-catalog input:checked"
        )
    ).map(input => input.value);

    if (!models.length) {

        $("download-status").textContent =
            "Select at least one model.";

        return;
    }

    $("download-models").disabled = true;
    $("refresh-models").disabled = true;

    try {

        const job = await modelRequest(
            "/v1/stt/downloads",
            {
                method: "POST",
                body: JSON.stringify({ models })
            }
        );

        while (true) {

            const progress = await modelRequest(
                `/v1/stt/downloads/${job.id}`
            );

            $("download-status").textContent =
                `${progress.status} | ` +
                `${progress.completed.length}/${models.length}` +
                (progress.current_model
                    ? ` | ${progress.current_model}`
                    : "");

            if (progress.status === "completed") {
                break;
            }

            if (progress.status === "failed") {
                throw new Error(progress.error);
            }

            await new Promise(
                resolve => setTimeout(resolve, 2000)
            );
        }

        await refreshModels();

    } catch (error) {

        $("download-status").textContent = error.message;

    } finally {

        $("download-models").disabled = false;
        $("refresh-models").disabled = false;
    }
}


async function activateSelectedModel() {

    const model = $("active-model").value;
    const device = $("stt-device").value;

    if (!model) {
        $("model-status").textContent =
            "Download and select a model first.";

        return;
    }

    $("activate-model").disabled = true;
    $("record-button").disabled = true;

    $("model-status").textContent =
        `Loading ${model} on ${device}...`;

    try {

        const config = await modelRequest(
            "/v1/stt/configuration",
            {
                method: "PUT",
                body: JSON.stringify({
                    model,
                    device
                })
            }
        );

        showConfiguration(config);

    } catch (error) {

        $("model-status").textContent = error.message;

    } finally {

        $("activate-model").disabled = false;
        $("record-button").disabled = false;
    }
}


$("refresh-models").addEventListener(
    "click",
    refreshModels
);

$("download-models").addEventListener(
    "click",
    downloadSelectedModels
);

$("activate-model").addEventListener(
    "click",
    activateSelectedModel
);
