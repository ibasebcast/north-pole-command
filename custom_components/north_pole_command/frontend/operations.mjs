/* Shared, read-only operations display. All published text is escaped. */
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function operationsMarkup(data) {
  if (!data) return '';
  return `<link rel="stylesheet" href="/north_pole_command_static/operations.css?v=0.5.0">
  <div class="npc-ops"><div class="npc-banner"><div><small>WORKSHOP NETWORK / FIELD OPERATIONS</small><h2>Christmas Operations Center</h2></div><span class="npc-online">● SIGNAL ACTIVE</span></div>
  <div class="npc-grid">
  <article><h3>Field assignment</h3><strong>${esc(data.household || 'Holiday field office')}</strong><p>${esc(data.crew || 'Elf crew on duty')}</p><p>${esc(data.mission || 'Spread Christmas cheer')}</p></article>
  <article><h3>Workshop dispatch</h3><p>${esc(data.dispatch)}</p><p>☕ Cocoa breaks: ${esc(data.cocoa)}</p><small>${esc(data.date)} / Daily briefing</small></article>
  <article><h3>Gift workshop</h3>${data.workshop.map(x=>`<label>${esc(x.label)} <strong>${esc(x.progress)}%</strong></label><progress max="100" value="${esc(x.progress)}"></progress>`).join('')}</article>
  <article><h3>Christmas Eve readiness</h3>${data.readiness.map(x=>`<div class="npc-line"><span>${esc(x.label)}</span><strong>${esc(x.status)}</strong></div>`).join('')}</article>
  ${data.members.length ? `<article class="npc-wide"><h3>Christmas spirit missions</h3>${data.members.map(x=>`<div class="npc-line"><div><strong>${esc(x.name)}</strong><p>${esc(x.note)}</p></div><span>${esc(x.status)}</span></div>`).join('')}</article>`:''}
  </div><small class="npc-foot">NORTH POLE COMMAND • FESTIVE FIELD NETWORK</small></div>`;
}
