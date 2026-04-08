/**
 * Email Triage Environment – Admin Panel Logic
 */

const API = '';

// ── Tab Switching ───────────────────────────────────────────────────────

function switchTab(tab, btn) {
  document.querySelectorAll('.task-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');

  document.getElementById('panelEmails').style.display = tab === 'emails' ? 'block' : 'none';
  document.getElementById('panelLogs').style.display = tab === 'logs' ? 'block' : 'none';
  document.getElementById('panelTasks').style.display = tab === 'tasks' ? 'block' : 'none';

  if (tab === 'emails') loadEmails();
  if (tab === 'logs') loadLogs();
  if (tab === 'tasks') loadTasks();
}

// ── Emails CRUD ─────────────────────────────────────────────────────────

async function loadEmails() {
  try {
    const res = await fetch(`${API}/admin/emails`);
    const emails = await res.json();
    const tbody = document.getElementById('emailsTableBody');

    tbody.innerHTML = emails.map(e => `
      <tr>
        <td><code style="font-size:0.75rem">${esc(e.id)}</code></td>
        <td>${esc(e.sender)}</td>
        <td>${esc(e.subject)}</td>
        <td><span class="badge badge--${e.category}">${e.category}</span></td>
        <td>${e.priority || '—'}</td>
        <td>
          <div class="btn-group">
            <button class="btn btn--ghost" onclick='openEditModal(${JSON.stringify(e).replace(/'/g, "&#39;")})'>Edit</button>
            <button class="btn btn--danger" onclick="deleteEmail('${e.id}')">Del</button>
          </div>
        </td>
      </tr>
    `).join('');
  } catch (err) {
    console.error('Failed to load emails:', err);
  }
}

async function deleteEmail(id) {
  if (!confirm('Delete this email?')) return;
  try {
    await fetch(`${API}/admin/emails/${id}`, { method: 'DELETE' });
    loadEmails();
  } catch (err) {
    console.error('Delete failed:', err);
  }
}

// ── Modal ───────────────────────────────────────────────────────────────

let editingId = null;

function openAddModal() {
  editingId = null;
  document.getElementById('modalTitle').textContent = 'Add Email';
  document.getElementById('emailForm').reset();
  document.getElementById('formEmailId').value = '';
  document.getElementById('emailModal').classList.add('open');
}

function openEditModal(email) {
  editingId = email.id;
  document.getElementById('modalTitle').textContent = 'Edit Email';
  document.getElementById('formEmailId').value = email.id;
  document.getElementById('formSender').value = email.sender || '';
  document.getElementById('formSubject').value = email.subject || '';
  document.getElementById('formBody').value = email.body || '';
  document.getElementById('formCategory').value = email.category || 'normal';
  document.getElementById('formPriority').value = email.priority || 'low';
  document.getElementById('formExpectedReply').value = email.expected_reply || '';
  document.getElementById('emailModal').classList.add('open');
}

function closeModal() {
  document.getElementById('emailModal').classList.remove('open');
  editingId = null;
}

async function handleEmailSubmit(e) {
  e.preventDefault();

  const email = {
    sender: document.getElementById('formSender').value,
    subject: document.getElementById('formSubject').value,
    body: document.getElementById('formBody').value,
    category: document.getElementById('formCategory').value,
    priority: document.getElementById('formPriority').value,
    expected_reply: document.getElementById('formExpectedReply').value,
    timestamp: new Date().toISOString(),
  };

  try {
    if (editingId) {
      await fetch(`${API}/admin/emails/${editingId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(email),
      });
    } else {
      await fetch(`${API}/admin/emails`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(email),
      });
    }
    closeModal();
    loadEmails();
  } catch (err) {
    console.error('Save failed:', err);
  }
}

// ── Logs ────────────────────────────────────────────────────────────────

async function loadLogs() {
  try {
    const res = await fetch(`${API}/admin/logs`);
    const logs = await res.json();
    const el = document.getElementById('logsContent');

    if (!logs.length) {
      el.innerHTML = '<p style="color: var(--text-muted); font-size: 0.9rem;">No logs available yet. Complete an episode to generate logs.</p>';
      return;
    }

    el.innerHTML = logs.map((log, i) => `
      <div class="card" style="margin-bottom: 16px; padding: 16px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <strong>Episode ${i + 1}: ${esc(log.task)}</strong>
          <span class="badge badge--${log.difficulty}">${log.difficulty}</span>
        </div>
        <div style="display: flex; gap: 24px; font-size: 0.9rem; color: var(--text-secondary);">
          <span>Emails: <strong>${log.total_emails}</strong></span>
          <span>Total Reward: <strong style="color: ${log.total_reward >= 0 ? 'var(--success)' : 'var(--danger)'};">${log.total_reward.toFixed(2)}</strong></span>
        </div>
        ${log.history && log.history.length ? `
          <details style="margin-top: 8px;">
            <summary style="cursor: pointer; color: var(--text-muted); font-size: 0.85rem;">Show ${log.history.length} actions</summary>
            <div style="margin-top: 8px;">
              ${log.history.map(h => `
                <div class="history-item">
                  <span class="history-item__action">${esc(h.email_id)} → ${esc(String(h.action))}</span>
                  <span class="history-item__reward ${h.reward >= 0 ? 'reward--positive' : 'reward--negative'}">${h.reward >= 0 ? '+' : ''}${h.reward.toFixed(2)}</span>
                </div>
              `).join('')}
            </div>
          </details>
        ` : ''}
      </div>
    `).join('');
  } catch (err) {
    console.error('Failed to load logs:', err);
  }
}

// ── Tasks ───────────────────────────────────────────────────────────────

async function loadTasks() {
  try {
    const res = await fetch(`${API}/admin/tasks`);
    const tasks = await res.json();
    const grid = document.getElementById('tasksGrid');

    grid.innerHTML = tasks.map(t => `
      <div class="card">
        <div class="card__title" style="justify-content: space-between;">
          ${esc(t.name)}
          <span class="badge badge--${t.difficulty}">${t.difficulty}</span>
        </div>
        <p style="color: var(--text-secondary); font-size: 0.9rem; margin-bottom: 12px;">${esc(t.description)}</p>
        <div style="font-size: 0.85rem; color: var(--text-muted);">
          <div>Type: <strong>${t.action_type}</strong></div>
          ${t.labels.length ? `<div>Labels: <code>${t.labels.join(', ')}</code></div>` : ''}
        </div>
      </div>
    `).join('');
  } catch (err) {
    console.error('Failed to load tasks:', err);
  }
}

// ── Helpers ─────────────────────────────────────────────────────────────

function esc(str) {
  const d = document.createElement('div');
  d.textContent = str;
  return d.innerHTML;
}

// ── Init ────────────────────────────────────────────────────────────────
loadEmails();
