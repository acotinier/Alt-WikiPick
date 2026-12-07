// L'ouverture des paquets, hors de l'écran : elle continue (et reste suivie) quand on change de page.
// Le serveur ouvre les paquets un par un (packs_start) ; on lui demande toutes les 300 ms ce qui est arrivé (appel à NOTRE serveur,
// pas au jeu), et chaque paquet est posé sur la table dès que sa réponse est là.
import { call } from './api.js';
import { app, collectionChanged, refreshMe, toast } from './store.svelte.js';

export const pk = $state({ running: false, busy: false, wanted: 0, done: 0, note: '', resume: 0 });
// Les paquets posés sur la table pendant cette visite, le plus récent d'abord. Les cartes ne changent pas : pas de proxys.
class Table { rows = $state.raw([]); }
export const table = new Table();

let seq = 0, jobId = 0, seen = 0, following = false;
export function lay(cards, extra = {}) {
  table.rows = [{ key: ++seq, ts: Date.now() / 1000, cards, gold: false, demo: false, ...extra }, ...table.rows].slice(0, 1000); // autant qu'un lot peut en ouvrir ; l'écran n'en dessine qu'une partie
  if (extra.ticket) toast('Un tour de roue offert avec ce paquet !', 'good', 6000);
}
export const clearTable = () => { table.rows = []; };
export const setMe = (me) => { if (me) { app.me = { ...app.me, ...me }; app.meAt = Date.now(); } };

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function take(job) {
  if (job.id !== jobId) { jobId = job.id; seen = 0; }
  const fresh = job.packs.slice(Math.max(0, seen - job.after)); // une réponse en retard ne repose jamais un paquet déjà là
  fresh.forEach((cards, i) => lay(cards, { number: seen + i + 1, of: job.wanted, ticket: !!job.tickets?.includes(seen + i) }));
  seen += fresh.length;
  pk.running = job.running; pk.wanted = job.wanted; pk.done = seen;
  if (fresh.length || !job.running) setMe(job.me);
}

async function finish(job) {
  const rest = job.wanted - job.done;
  pk.resume = 0;
  pk.note = '';
  if (job.stopped === 'challenge') { pk.resume = rest; pk.note = 'Le site demande sa vérification avant de continuer.'; }
  else if (job.stopped === 'error') pk.note = `Arrêt après ${job.done} paquet${job.done > 1 ? 's' : ''} : ${job.error}`;
  else if (job.stopped === 'empty') pk.note = 'Plus de paquet en réserve.';
  else if (job.stopped === 'away') pk.note = "L'ouverture s'est arrêtée pendant que l'appli ne répondait plus.";
  else if (job.stopped === 'stopped') pk.note = `Arrêté après ${job.done} paquet${job.done > 1 ? 's' : ''}.`;
  call('pack_seen'); // « les cartes sont à l'écran », comme le fait le site
  collectionChanged();
  await refreshMe();
}

async function follow() {
  if (following) return;
  following = true;
  let misses = 0;
  try {
    while (pk.running) {
      await sleep(300);
      const r = await call('packs_job', seen);
      if (!r.ok || !r.job) {
        if (r.expired || ++misses > 20) { pk.running = false; if (!r.expired) pk.note = 'Suivi interrompu : tes cartes sont dans ta collection.'; }
        continue;
      }
      misses = 0;
      take(r.job);
      if (!r.job.running) await finish(r.job);
    }
  } finally {
    following = false;
  }
}

// -> 'challenge' quand le site veut sa vérification avant ; l'appelant pose alors la question au joueur.
export async function startPacks(count, proof) {
  if (pk.busy || pk.running) return null;
  pk.busy = true;
  const r = await (proof ? call('packs_start', count, proof.defi, proof.rep) : call('packs_start', count));
  pk.busy = false;
  if (!r.ok) {
    if (r.expired) return null;
    if (r.challenge && !proof) return 'challenge';
    toast(r.error || 'Ouverture impossible', 'error');
    return null;
  }
  pk.note = ''; pk.resume = 0; pk.running = true;
  jobId = 0;
  take(r.job);
  if (r.job.running) follow(); else await finish(r.job);
  return null;
}

export const stopPacks = () => call('packs_stop');

// Après un rechargement : si un lot tourne encore côté serveur, on le reprend là où il est (rien n'est relancé).
export async function resumePacks() {
  if (pk.running || pk.busy) return;
  const r = await call('packs_job', 0);
  if (r.ok && r.job && r.job.running && !pk.running) { take(r.job); follow(); }
}
