(function () {
  'use strict';

  const REFRESH_MS = 60000;

  function escapeHtml(value) {
    const element = document.createElement('span');
    element.textContent = String(value == null ? '' : value);
    return element.innerHTML;
  }

  function itemHtml(item) {
    return `<a class="production-ticker__item" href="${escapeHtml(item.url)}" data-modal-navigate title="Abrir ${escapeHtml(item.etapa)}">
      <span aria-hidden="true">${escapeHtml(item.icono)}</span>
      <span class="production-ticker__stage">${escapeHtml(item.etapa)}</span>
      <span>Orden ${escapeHtml(item.orden)}</span>
      <span>· ${escapeHtml(item.cliente)}</span>
      <span class="production-ticker__state">· ${escapeHtml(item.estado)}</span>
    </a>`;
  }

  function render(track, items) {
    if (!items.length) {
      track.style.removeProperty('--ticker-duration');
      track.innerHTML = '<span class="production-ticker__empty">No hay órdenes activas en tus etapas autorizadas.</span>';
      return;
    }

    const content = items.map(itemHtml).join('');
    track.innerHTML = content + content;
    track.style.setProperty('--ticker-duration', `${Math.max(32, items.length * 6)}s`);
  }

  async function refresh(container, track) {
    try {
      const response = await fetch(container.dataset.url, {
        headers: {'X-Requested-With': 'XMLHttpRequest'},
        credentials: 'same-origin'
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      render(track, Array.isArray(data.items) ? data.items : []);
    } catch (error) {
      track.innerHTML = '<span class="production-ticker__empty">No fue posible consultar la actividad.</span>';
    }
  }

  function start() {
    const container = document.querySelector('[data-production-ticker]');
    const track = container && container.querySelector('[data-production-ticker-track]');
    if (!container || !track) return;

    refresh(container, track);
    window.setInterval(() => refresh(container, track), REFRESH_MS);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
