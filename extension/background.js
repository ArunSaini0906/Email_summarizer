const DEFAULT_API_BASE = 'http://localhost:8000';
const STATE = {
  summary: '',
  emailText: '',
  loading: false,
  error: null,
  streaming: false,
};

async function getSettings() {
  const { apiBaseUrl = DEFAULT_API_BASE, apiKey = '' } = await chrome.storage.sync.get(['apiBaseUrl', 'apiKey']);
  return { apiBaseUrl, apiKey };
}

async function summarizeEmail(emailText, forceRegenerate = false) {
  const { apiBaseUrl, apiKey } = await getSettings();
  if (!emailText || !emailText.trim()) {
    throw new Error('No email content available');
  }

  const response = await fetch(`${apiBaseUrl.replace(/\/$/, '')}/summarize`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(apiKey ? { 'X-API-Key': apiKey } : {}),
    },
    body: JSON.stringify({ email_text: emailText, regenerate: forceRegenerate }),
  });

  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Summarization failed with status ${response.status}`);
  }

  return response.json();
}

async function streamSummarizeEmail(emailText) {
  const { apiBaseUrl, apiKey } = await getSettings();
  const wsUrl = apiBaseUrl.replace(/^http/, 'ws').replace(/\/$/, '') + '/ws/summarize';
  return new Promise((resolve, reject) => {
    const socket = new WebSocket(wsUrl);
    const frames = [];

    socket.addEventListener('open', () => {
      STATE.streaming = true;
      socket.send(JSON.stringify({ email_text: emailText, api_key: apiKey }));
    });

    socket.addEventListener('message', (event) => {
      const payload = JSON.parse(event.data);
      frames.push(payload);
      if (payload.type === 'final') {
        STATE.summary = payload.summary || '';
        STATE.emailText = emailText;
        STATE.streaming = false;
        chrome.runtime.sendMessage({ type: 'SUMMARY_UPDATED', payload });
        socket.close();
        resolve({ ok: true, payload, frames });
      }
    });

    socket.addEventListener('error', () => {
      STATE.streaming = false;
      reject(new Error('Streaming summary connection failed'));
    });
  });
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  const isAsync = true;
  if (message.type === 'SUMMARIZE_EMAIL') {
    STATE.loading = true;
    const worker = message.forceRegenerate ? summarizeEmail : streamSummarizeEmail;
    worker(message.emailText, message.forceRegenerate)
      .then((payload) => {
        STATE.summary = payload.summary;
        STATE.emailText = message.emailText;
        STATE.loading = false;
        STATE.error = null;
        chrome.runtime.sendMessage({ type: 'SUMMARY_UPDATED', payload });
        sendResponse({ ok: true, payload });
      })
      .catch((error) => {
        STATE.loading = false;
        STATE.error = error.message;
        sendResponse({ ok: false, error: error.message });
      });
    return isAsync;
  }

  if (message.type === 'GET_SUMMARY_STATE') {
    sendResponse({ ok: true, state: STATE });
    return false;
  }

  if (message.type === 'COPY_SUMMARY') {
    sendResponse({ ok: true, note: 'Clipboard handled by content or popup context' });
    return false;
  }

  return false;
});
