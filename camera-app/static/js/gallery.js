/**
 * gallery.js — Gallery interactions: delete, lightbox, share panel
 */

// ── Delete Media (using Event Delegation) ───────────────────────────────────

document.addEventListener('click', async (e) => {
  const btn = e.target.closest('.delete-btn');
  if (!btn) return;

  e.preventDefault();
  const mediaId = btn.dataset.id;
  
  if (!confirm('Permanently delete this media?')) return;

  try {
    console.log(`Attempting to delete media ID: ${mediaId}`);
    const res = await fetch(`/gallery/delete/${mediaId}`, { 
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      }
    });

    if (!res.ok) {
      const errorText = await res.text();
      throw new Error(`Server returned ${res.status}: ${errorText}`);
    }

    const data = await res.json();
    if (data.success) {
      const card = document.getElementById(`media-card-${mediaId}`);
      if (card) {
        card.style.transform = 'scale(0)';
        card.style.opacity = '0';
        setTimeout(() => card.remove(), 300);
      }
      showToast('Media deleted.', 'success');
    } else {
      showToast(data.error || 'Delete failed.', 'error');
    }
  } catch (err) {
    console.error('Delete error:', err);
    showToast(`Delete failed: ${err.message}`, 'error');
  }
});

// ── Lightbox ───────────────────────────────────────────────────────────────

const lightbox  = document.getElementById('lightbox');
const lbContent = document.getElementById('lb-content');

document.querySelectorAll('.media-thumb').forEach(thumb => {
  thumb.addEventListener('click', () => {
    const src  = thumb.dataset.src;
    const type = thumb.dataset.type;
    lbContent.innerHTML = '';
    if (type === 'image') {
      const img = document.createElement('img');
      img.src = src; img.className = 'lb-media';
      lbContent.appendChild(img);
    } else {
      const vid = document.createElement('video');
      vid.src = src; vid.controls = true; vid.autoplay = true; vid.className = 'lb-media';
      lbContent.appendChild(vid);
    }
    lightbox.classList.remove('hidden');
    lightbox.classList.add('visible');
  });
});

document.getElementById('lb-close')?.addEventListener('click', closeLightbox);
lightbox?.addEventListener('click', e => { if (e.target === lightbox) closeLightbox(); });

function closeLightbox() {
  lightbox.classList.remove('visible');
  setTimeout(() => {
    lightbox.classList.add('hidden');
    lbContent.innerHTML = '';
  }, 250);
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && lightbox && !lightbox.classList.contains('hidden')) closeLightbox();
});

// ── Toast Notifications ────────────────────────────────────────────────────

function showToast(msg, type = 'info') {
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = msg;
  document.getElementById('toast-container').appendChild(toast);
  requestAnimationFrame(() => toast.classList.add('show'));
  setTimeout(() => {
    toast.classList.remove('show');
    setTimeout(() => toast.remove(), 400);
  }, 3000);
}
