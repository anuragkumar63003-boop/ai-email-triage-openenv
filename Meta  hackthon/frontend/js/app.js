/**
 * Email Triage Environment – Main UI Logic
 */

const API = '';
let currentTask = 'easy';
let isRunning = false;
let correctCount = 0;
let totalActions = 0;

// ── Task Selection ──────────────────────────────────────────────────────

document.querySelectorAll('.task-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.task-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentTask = btn.dataset.task;
    startTask();
  });
});

async function startTask() {
  correctCount = 0;
  totalActions = 0;
  hideDoneOverlay();
  clearHistory();

  try {
    const res = await fetch(`${API}/env/reset`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ task: currentTask }),
    });
    const obs = await res.json();
    isRunning = true;
    renderEmail(obs);
    renderActionPanel();
    updateStats();
  } catch (err) {
    console.error('Reset failed:', err);
  }
}

// ── Email Rendering ─────────────────────────────────────────────────────

function renderEmail(obs) {
  if (!obs) return;
  const el = document.getElementById('emailContent');
  el.innerHTML = `
    <div class="email__meta">
      <span class="email__sender">📤 ${escHtml(obs.sender)}</span>
      <span class="email__time">${new Date(obs.timestamp).toLocaleString()}</span>
    </div>
    <div class="email__subject">${escHtml(obs.subject)}</div>
    <div class="email__body">${escHtml(obs.body)}</div>
  `;
}

function renderPlaceholder() {
  document.getElementById('emailContent').innerHTML = `
    <div class="email__placeholder">
      <div class="email__placeholder-icon">📬</div>
      <p>Select a task and start triaging</p>
    </div>
  `;
}

// ── Action Panel ────────────────────────────────────────────────────────

function renderActionPanel() {
  const panel = document.getElementById('actionPanel');

  if (currentTask === 'easy') {
    panel.innerHTML = `
      <div class="action-buttons">
        <button class="action-btn action-btn--spam" onclick="submitClassify('spam')">🚫 Spam</button>
        <button class="action-btn action-btn--normal" onclick="submitClassify('not_spam')">✅ Not Spam</button>
      </div>
    `;
  } else if (currentTask === 'medium') {
    panel.innerHTML = `
      <div class="action-buttons">
        <button class="action-btn action-btn--spam" onclick="submitClassify('spam')">🚫 Spam</button>
        <button class="action-btn action-btn--important" onclick="submitClassify('important')">⭐ Important</button>
        <button class="action-btn action-btn--normal" onclick="submitClassify('normal')">📄 Normal</button>
      </div>
    `;
  } else {
    panel.innerHTML = `
      <textarea class="reply-area" id="replyText" placeholder="Write your reply here..."></textarea>
      <button class="reply-submit" onclick="submitReply()">Send Reply →</button>
    `;
  }
}

// ── Actions ─────────────────────────────────────────────────────────────

async function submitClassify(label) {
  if (!isRunning) return;
  disableActions();

  const body = {
    action: {
      classify: { label },
    },
  };

  await sendStep(body, label);
}

async function submitReply() {
  if (!isRunning) return;
  const text = document.getElementById('replyText')?.value?.trim();
  if (!text) return;
  disableActions();

  const body = {
    action: {
      reply: { reply_text: text },
    },
  };

  await sendStep(body, text.substring(0, 40) + '…');
}

async function sendStep(body, actionLabel) {
  try {
    const res = await fetch(`${API}/env/step`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await res.json();

    totalActions++;
    if (data.reward.score >= 1) correctCount++;

    showRewardToast(data.reward);
    addHistoryItem(actionLabel, data.reward);

    if (data.done) {
      isRunning = false;
      showDoneOverlay(data.info);
    } else {
      renderEmail(data.observation);
      renderActionPanel();
    }

    updateStats();
  } catch (err) {
    console.error('Step failed:', err);
    enableActions();
  }
}

// ── Stats ───────────────────────────────────────────────────────────────

async function updateStats() {
  try {
    const res = await fetch(`${API}/env/state`);
    const state = await res.json();

    document.getElementById('statProgress').textContent =
      `${state.current_index} / ${state.total_emails}`;
    document.getElementById('statReward').textContent =
      state.cumulative_reward.toFixed(2);
    document.getElementById('statTask').textContent =
      state.difficulty.charAt(0).toUpperCase() + state.difficulty.slice(1);

    const pct = state.total_emails > 0
      ? (state.current_index / state.total_emails) * 100
      : 0;
    document.getElementById('progressFill').style.width = pct + '%';

    if (totalActions > 0) {
      const acc = ((correctCount / totalActions) * 100).toFixed(0);
      document.getElementById('statAccuracy').textContent = acc + '%';
    }
  } catch (err) { /* ignore */ }
}

// ── Reward Toast ────────────────────────────────────────────────────────

function showRewardToast(reward) {
  const existing = document.querySelector('.reward-toast');
  if (existing) existing.remove();

  const cls = reward.score > 0 ? 'positive' : reward.score < 0 ? 'negative' : 'neutral';
  const sign = reward.score > 0 ? '+' : '';
  const toast = document.createElement('div');
  toast.className = `reward-toast reward-toast--${cls}`;
  toast.innerHTML = `${sign}${reward.score.toFixed(2)} &nbsp;·&nbsp; ${escHtml(reward.feedback)}`;
  document.body.appendChild(toast);

  setTimeout(() => toast.remove(), 2800);
}

// ── History ─────────────────────────────────────────────────────────────

function addHistoryItem(action, reward) {
  const list = document.getElementById('historyList');
  if (list.querySelector('p')) list.innerHTML = '';

  const cls = reward.score > 0 ? 'positive' : reward.score < 0 ? 'negative' : 'neutral';
  const sign = reward.score > 0 ? '+' : '';
  const item = document.createElement('div');
  item.className = 'history-item';
  item.innerHTML = `
    <span class="history-item__action">${escHtml(action)}</span>
    <span class="history-item__reward reward--${cls}">${sign}${reward.score.toFixed(2)}</span>
  `;
  list.prepend(item);
}

function clearHistory() {
  document.getElementById('historyList').innerHTML =
    '<p style="color: var(--text-muted); font-size: 0.85rem; padding: 8px;">No actions yet.</p>';
}

// ── Done Overlay ────────────────────────────────────────────────────────

function showDoneOverlay(info) {
  const overlay = document.getElementById('doneOverlay');
  document.getElementById('doneScore').textContent =
    `Total Reward: ${(info.total_reward || 0).toFixed(2)}`;
  overlay.classList.add('show');
}

function hideDoneOverlay() {
  document.getElementById('doneOverlay').classList.remove('show');
}

// ── Helpers ─────────────────────────────────────────────────────────────

function disableActions() {
  document.querySelectorAll('.action-btn, .reply-submit').forEach(b => b.disabled = true);
}

function enableActions() {
  document.querySelectorAll('.action-btn, .reply-submit').forEach(b => b.disabled = false);
}

function escHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// ── Init ────────────────────────────────────────────────────────────────

startTask();
