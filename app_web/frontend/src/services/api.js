const API_BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/+$/, '');

const ACCESS_KEY = 'haleun_access_token';
const REFRESH_KEY = 'haleun_refresh_token';

let refreshInFlight = null;

export function getStoredTokens() {
  const localAccess = localStorage.getItem(ACCESS_KEY);
  const localRefresh = localStorage.getItem(REFRESH_KEY);
  if (localAccess || localRefresh) {
    return { access: localAccess, refresh: localRefresh, storage: 'local' };
  }

  const sessionAccess = sessionStorage.getItem(ACCESS_KEY);
  const sessionRefresh = sessionStorage.getItem(REFRESH_KEY);
  if (sessionAccess || sessionRefresh) {
    return { access: sessionAccess, refresh: sessionRefresh, storage: 'session' };
  }

  return { access: null, refresh: null, storage: 'local' };
}

export function clearStoredTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
  sessionStorage.removeItem(ACCESS_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
}

export function setStoredTokens({ access, refresh, remember }) {
  const current = getStoredTokens();
  const useLocal = remember !== undefined ? Boolean(remember) : current.storage !== 'session';
  const target = useLocal ? localStorage : sessionStorage;
  const other = useLocal ? sessionStorage : localStorage;

  other.removeItem(ACCESS_KEY);
  other.removeItem(REFRESH_KEY);

  if (access) {
    target.setItem(ACCESS_KEY, access);
  }
  if (refresh) {
    target.setItem(REFRESH_KEY, refresh);
  }
}

function extractErrorMessage(data, fallback) {
  if (!data) return fallback;
  if (typeof data === 'string') return data;
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.non_field_errors) && data.non_field_errors.length > 0) {
    return String(data.non_field_errors[0]);
  }
  for (const [field, value] of Object.entries(data)) {
    if (Array.isArray(value) && value.length > 0) {
      return `${field}: ${value[0]}`;
    }
    if (typeof value === 'string' && value.trim()) {
      return `${field}: ${value}`;
    }
  }
  return fallback;
}

async function refreshAccessToken() {
  if (refreshInFlight) {
    return refreshInFlight;
  }

  refreshInFlight = (async () => {
    const { refresh } = getStoredTokens();
    if (!refresh) {
      return null;
    }

    const response = await fetch(`${API_BASE_URL}/auth/token/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh }),
    });

    if (!response.ok) {
      clearStoredTokens();
      return null;
    }

    const data = await response.json();
    setStoredTokens({
      access: data.access,
      refresh: data.refresh || refresh,
    });
    return data.access;
  })().finally(() => {
    refreshInFlight = null;
  });

  return refreshInFlight;
}

export async function apiRequest(path, { method = 'GET', body, auth = true, retry = true } = {}) {
  const isFormData = body instanceof FormData;
  const headers = isFormData ? {} : { 'Content-Type': 'application/json' };
  if (auth) {
    const { access } = getStoredTokens();
    if (access) {
      headers.Authorization = `Bearer ${access}`;
    }
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    credentials: 'include',
    body: isFormData ? body : body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (response.status === 401 && auth && retry) {
    const nextAccess = await refreshAccessToken();
    if (nextAccess) {
      return apiRequest(path, { method, body, auth, retry: false });
    }
  }

  const contentType = response.headers.get('content-type') || '';
  const data = contentType.includes('application/json') ? await response.json() : null;

  if (!response.ok) {
    const error = new Error(extractErrorMessage(data, `Error ${response.status}`));
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

export function loginApi({ email, password }) {
  return apiRequest('/auth/token/', {
    method: 'POST',
    body: { email, password },
    auth: false,
    retry: false,
  });
}

export function registerApi({ name, email, program, password, password_confirm }) {
  return apiRequest('/auth/register/', {
    method: 'POST',
    body: { name, email, program, password, password_confirm },
    auth: false,
    retry: false,
  });
}

export function logoutApi(refresh) {
  return apiRequest('/auth/logout/', {
    method: 'POST',
    body: { refresh },
    auth: true,
    retry: false,
  });
}

export function createAdminSessionApi() {
  return apiRequest('/auth/admin-session/', {
    method: 'POST',
    body: {},
  });
}

export function adminCrudApi(resource, { method = 'GET', id, body } = {}) {
  const path = `/admin/data/${resource}/${id ? `${id}/` : ''}`;
  return apiRequest(path, { method, body });
}

export function getMeApi() {
  return apiRequest('/auth/me/', { method: 'GET' });
}

export function updateMeApi(payload) {
  return apiRequest('/auth/me/', { method: 'PATCH', body: payload });
}

export function startLowestLevelApi(language_code = 'en') {
  return apiRequest('/onboarding/start-lowest/', {
    method: 'POST',
    body: { language_code },
  });
}

export function getLessonsApi({ unit, type, status } = {}) {
  const params = new URLSearchParams();
  if (unit) params.set('unit', unit);
  if (type) params.set('type', type);
  if (status) params.set('status', status);
  const query = params.toString();
  return apiRequest(`/lessons/${query ? `?${query}` : ''}`, { method: 'GET' });
}

export function getLessonApi(lessonId) {
  return apiRequest(`/lessons/${lessonId}/`, { method: 'GET' });
}

export function completeLessonApi(lessonId, payload) {
  return apiRequest(`/lessons/${lessonId}/complete/`, {
    method: 'POST',
    body: payload,
  });
}

export function startConversationApi({ mode, lessonId, interestCategoryId }) {
  const body = { mode };
  if (mode === 'lesson') {
    body.lesson_id = lessonId;
  } else {
    body.interest_category_id = interestCategoryId;
  }
  return apiRequest('/conversation/start/', { method: 'POST', body });
}

export function conversationTurnApi(sessionId, audio) {
  const formData = new FormData();

  const extension = audio.type.includes('mp4')
    ? 'mp4'
    : audio.type.includes('ogg')
      ? 'ogg'
      : 'webm';

  formData.append('session_id', String(sessionId));
  formData.append('audio', audio, `learner.${extension}`);

  return apiRequest('/conversation/turn/', {
    method: 'POST',
    body: formData,
  });
}

export function finishConversationApi(sessionId) {
  return apiRequest(`/conversation/${sessionId}/finish/`, {
    method: 'POST',
    body: {},
  });
}

export function getInterestCategoriesApi() {
  return apiRequest('/interest-categories/', { method: 'GET' });
}

export function getExamsApi() {
  return apiRequest('/exams/', { method: 'GET' });
}

export function getExamApi(examId) {
  return apiRequest(`/exams/${examId}/`, { method: 'GET' });
}

export function submitExamApi(examId, answers) {
  return apiRequest(`/exams/${examId}/submit/`, {
    method: 'POST',
    body: { answers },
  });
}

export function getExamResultsApi() {
  return apiRequest('/exams/results/', { method: 'GET' });
}

export function getAIModelsApi() {
  return apiRequest('/ai/models/');
}

export function selectAIModelApi(modelId) {
  return apiRequest('/ai/models/', {
    method: 'PATCH',
    body: { model_id: modelId },
  });
}

export function getSpeechStatusApi() {
  return apiRequest('/admin/speech/status/');
}

export function getSpeechConfigurationApi() {
  return apiRequest('/admin/speech/configuration/');
}

export function updateSpeechConfigurationApi(configuration) {
  return apiRequest('/admin/speech/configuration/', {
    method: 'PUT',
    body: configuration,
  });
}

export function getSpeechModelsApi() {
  return apiRequest('/admin/speech/models/');
}

export function getSpeechCapabilitiesApi() {
  return apiRequest('/admin/speech/capabilities/');
}

export function downloadSpeechModelsApi(models) {
  return apiRequest('/admin/speech/models/', {
    method: 'POST',
    body: { models },
  });
}

export function getSpeechDownloadStatusApi(jobId) {
  return apiRequest(`/admin/speech/downloads/${jobId}/`);
}
