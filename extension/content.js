const SUMMARY_PANEL_ID = 'ai-email-summarizer-panel';
const SUMMARY_BUTTON_ID = 'ai-email-summarizer-button';

function extractEmailContent() {
  const selectors = [
    '[role="main"]',
    '.a3s',
    '[data-message-id]',
    '.message-body',
    '.gmail_default',
    '.ii.gt',
  ];

  for (const selector of selectors) {
    const nodes = document.querySelectorAll(selector);
    if (nodes.length) {
      const text = Array.from(nodes)
        .map((node) => node.innerText || node.textContent || '')
        .join('\n')
        .trim();
      if (text) {
        return text;
      }
    }
  }

  return document.body?.innerText?.trim() || '';
}

function ensurePanel() {
  let panel = document.getElementById(SUMMARY_PANEL_ID);
  if (panel) {
    return panel;
  }

  panel = document.createElement('aside');
  panel.id = SUMMARY_PANEL_ID;
  panel.className = 'ai-summary-panel';
  panel.innerHTML = `
    <div class="ai-summary-header">
      <strong>Email Summary</strong>
      <button type="button" data-action="close">×</button>
    </div>
    <div class="ai-summary-body">
      <div class="ai-summary-status">Ready to summarize the current email.</div>
      <div class="ai-summary-content"></div>
    </div>
    <div class="ai-summary-actions">
      <button type="button" data-action="summarize">Summarize Email</button>
      <button type="button" data-action="regenerate">Regenerate</button>
      <button type="button" data-action="copy">Copy</button>
    </div>
  `;
  document.body.appendChild(panel);

  panel.querySelector('[data-action="close"]')?.addEventListener('click', () => {
    panel.style.display = 'none';
  });

  panel.querySelector('[data-action="summarize"]')?.addEventListener('click', () => requestSummary(false));
  panel.querySelector('[data-action="regenerate"]')?.addEventListener('click', () => requestSummary(true));
  panel.querySelector('[data-action="copy"]')?.addEventListener('click', copySummaryToClipboard);
  return panel;
}

function setPanelState({ loading = false, summary = '', error = null } = {}) {
  const panel = ensurePanel();
  const statusEl = panel.querySelector('.ai-summary-status');
  const contentEl = panel.querySelector('.ai-summary-content');
  if (loading) {
    panel.classList.add('loading');
    statusEl.textContent = 'Summarizing selected email...';
    contentEl.textContent = '';
    return;
  }

  panel.classList.remove('loading');
  if (error) {
    statusEl.textContent = error;
    contentEl.textContent = '';
    return;
  }

  statusEl.textContent = summary ? 'Summary ready.' : 'Ready to summarize the current email.';
  contentEl.textContent = summary;
}

async function requestSummary(forceRegenerate = false) {
  const panel = ensurePanel();
  const emailText = extractEmailContent();
  if (!emailText) {
    setPanelState({ error: 'No email content detected on this page.' });
    return { ok: false, error: 'No email content detected on this page.' };
  }

  setPanelState({ loading: true });
  const response = await chrome.runtime.sendMessage({ type: 'SUMMARIZE_EMAIL', emailText, forceRegenerate });
  if (!response?.ok) {
    setPanelState({ error: response?.error || 'Unable to summarize email.' });
    return { ok: false, error: response?.error || 'Unable to summarize email.' };
  }
  setPanelState({ summary: response.payload.summary });
  panel.style.display = 'block';
  return { ok: true, payload: response.payload };
}

async function copySummaryToClipboard() {
  const panel = ensurePanel();
  const summary = panel.querySelector('.ai-summary-content')?.textContent?.trim() || '';
  if (!summary) {
    setPanelState({ error: 'Nothing to copy yet.' });
    return;
  }
  await navigator.clipboard.writeText(summary);
  const statusEl = panel.querySelector('.ai-summary-status');
  if (statusEl) {
    statusEl.textContent = 'Copied to clipboard.';
  }
}

function injectSummarizeButton() {
  if (document.getElementById(SUMMARY_BUTTON_ID)) {
    return;
  }

  const button = document.createElement('button');
  button.id = SUMMARY_BUTTON_ID;
  button.className = 'ai-summary-floating-button';
  button.type = 'button';
  button.textContent = 'Summarize Email';
  button.addEventListener('click', () => requestSummary(false));
  document.body.appendChild(button);
}

function bootstrap() {
  ensurePanel();
  injectSummarizeButton();
}

bootstrap();
const observer = new MutationObserver(() => injectSummarizeButton());
observer.observe(document.documentElement, { childList: true, subtree: true });

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'REQUEST_EMAIL_SUMMARY') {
    requestSummary(Boolean(message.forceRegenerate))
      .then((result) => sendResponse(result))
      .catch((error) => sendResponse({ ok: false, error: error.message }));
    return true;
  }
  return false;
});
