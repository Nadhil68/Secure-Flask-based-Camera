/**
 * admin.js — Admin dashboard interactions
 */

// ── Live log search filter ──────────────────────────────────────────────────

const logSearch = document.getElementById('log-search');
logSearch?.addEventListener('input', () => {
  const query = logSearch.value.toLowerCase();
  document.querySelectorAll('#log-table tbody tr').forEach(row => {
    row.style.display = row.textContent.toLowerCase().includes(query) ? '' : 'none';
  });
});

// ── Auto-refresh stats every 30 s ──────────────────────────────────────────

function refreshStats() {
  const el = document.getElementById('last-updated');
  if (el) el.textContent = `Last updated: ${new Date().toLocaleTimeString()}`;
}
setInterval(refreshStats, 30000);

// ── Collapsible sections ────────────────────────────────────────────────────

document.querySelectorAll('.section-toggle').forEach(btn => {
  btn.addEventListener('click', () => {
    const target = document.getElementById(btn.dataset.target);
    if (!target) return;
    const isOpen = !target.classList.contains('collapsed');
    target.classList.toggle('collapsed', isOpen);
    btn.textContent = isOpen ? '▶ Show' : '▼ Hide';
  });
});
