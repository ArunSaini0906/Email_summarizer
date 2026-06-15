const apiBaseUrlInput = document.getElementById('apiBaseUrl');
const apiKeyInput = document.getElementById('apiKey');
const summarizeButton = document.getElementById('summarizeCurrent');
const refreshButton = document.getElementById('refreshSummary');
const copyButton = document.getElementById('copySummary');
const summaryOutput = document.getElementById('summaryOutput');
const summaryStatus = document.getElementById('summaryStatus');
const loadingIndicator = document.getElementById('loadingIndicator');
const themeToggle = document.getElementById('themeToggle');

function setLoading(isLoading) {
  loadingIndicator.classList.toggle('hidden', !isLoading);
  summarizeButton.disabled = isLoading;
  refreshButton.disabled = isLoading;
}

function setSummary(summary, status = 'Summary ready.') {
  summaryOutput.textContent = summary || '';
  summaryStatus.textContent = status;
}

async function persistSettings() {
  await chrome.storage.sync.set({
    apiBaseUrl: apiBaseUrlInput.value.trim() || 'http://localhost:8000',
    apiKey: apiKeyInput.value.trim(),
  });
}

async function loadSettings() {
  const { apiBaseUrl = 'http://localhost:8000', apiKey = '' } = await chrome.storage.sync.get(['apiBaseUrl', 'apiKey']);
  apiBaseUrlInput.value = apiBaseUrl;
  apiKeyInput.value = apiKey;
}

async function summarizeCurrentEmail(forceRegenerate = false) {
  setLoading(true);
  summaryStatus.textContent = 'Requesting summary from active tab...';
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) {
    setLoading(false);
    setSummary('', 'No active email tab found.');
    return;
  }

  const response = await chrome.tabs.sendMessage(tab.id, { type: 'REQUEST_EMAIL_SUMMARY', forceRegenerate });
  setLoading(false);
  if (!response?.ok) {
    setSummary('', response?.error || 'Unable to summarize current email.');
    return;
  }
  setSummary(response.payload.summary, 'Summary ready.');
}

async function copySummary() {
  await navigator.clipboard.writeText(summaryOutput.textContent || '');
  summaryStatus.textContent = 'Copied summary to clipboard.';
}

function applyTheme() {
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  document.body.dataset.theme = prefersDark ? 'dark' : 'light';
}

apiBaseUrlInput.addEventListener('change', persistSettings);
apiKeyInput.addEventListener('change', persistSettings);
summarizeButton.addEventListener('click', () => summarizeCurrentEmail(false));
refreshButton.addEventListener('click', () => summarizeCurrentEmail(true));
copyButton.addEventListener('click', copySummary);
themeToggle.addEventListener('click', () => {
  document.body.dataset.theme = document.body.dataset.theme === 'dark' ? 'light' : 'dark';
});

chrome.runtime.onMessage.addListener((message) => {
  if (message.type === 'SUMMARY_UPDATED') {
    setSummary(message.payload.summary, 'Summary updated in the background.');
  }
});

loadSettings();
applyTheme();
