<script module>
  let cache = null, cachedAt = 0; // l'atelier lu il y a moins d'une minute n'est pas redemandé au site en revenant sur la page
</script>

<script>
  // La fusion : 2 ou 3 cartes du même rang -> une carte du rang au-dessus, ou tout est perdu. Le lot automatique ne part qu'après
  // une double confirmation (bouton armé), fait une fusion à la fois, et s'arrête à l'objectif, à la moindre erreur ou sur « Arrêter ».
  import { call } from '../lib/api.js';
  import { color, fmt, plural } from '../lib/format.js';
  import { app, collectionChanged, openCard, refreshMe, toast } from '../lib/store.svelte.js';
  import { dismissFusion, fz, watchFusion } from '../lib/fusion.svelte.js';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Icon from '../ui/Icon.svelte';
  import Sheet from '../ui/Sheet.svelte';

  const name = (r) => app.names[r] || r;
  let st = $state.raw(null), rank = $state(null), size = $state(3), dups = $state(true), count = $state(30), help = $state(false);
  let sel = $state([]), page = $state(0), working = $state(false), failed = $state('');

  function show(d) {
    failed = ''; st = d; rank = d.rank; page = d.page; sel = [];
    if (d.recipes.length && !d.recipes.some((x) => x.rank === rank)) rank = d.recipes[0].rank;
    cache = d; cachedAt = Date.now();
  }
  async function load(r = rank, p = 0) {
    const d = await call('fusion_get', r, p);
    if (!d.ok) { failed = d.expired ? '' : d.error || 'Atelier indisponible.'; return; }
    show(d);
  }
  if (cache && Date.now() - cachedAt < 60000) show(cache); else load(null);

  const recipe = $derived(st && st.recipes.find((x) => x.rank === rank));
  const avail = $derived(recipe ? recipe.avail : 0);
  const fusions = $derived(Math.floor((Number(count) || 0) / size));
  const consumed = $derived(fusions * size);
  const minutes = $derived(Math.max(1, Math.ceil((fusions * 0.7) / 60)));
  const job = $derived(fz.job);
  const running = $derived(!!(job && job.running));

  const pick = (r) => { if (r !== rank && !running) load(r, 0); };
  const check = () => {
    if (fusions < 1) return `Au moins ${size} cartes.`;
    if (consumed > Math.max(avail, size)) return `Tu n'as que ${plural(avail, 'carte')} de ce rang.`;
    return null;
  };
  const setCount = (n) => { count = Math.max(size, Math.min(n, avail || n)); };

  async function start() {
    if (working || running) return;
    working = true;
    const r = await call('fusion_start', rank, consumed, size, dups);
    working = false;
    if (!r.ok) return r.expired ? undefined : toast(r.error || 'Lot impossible à lancer.', 'error');
    cache = null;
    fz.job = r.job; watchFusion();
  }
  const halt = () => call('fusion_stop');
  const finish = () => { dismissFusion(); cache = null; load(rank, 0); };
  const reasons = { done: 'Objectif atteint.', empty: 'Il ne reste plus assez de cartes éligibles.', stopped: 'Arrêté.', away: "Arrêté : l'appli n'a plus donné signe de vie (écran verrouillé ?)." };

  // à la main : on choisit les cartes une à une
  const toggle = (c) => { sel = sel.includes(c.id) ? sel.filter((i) => i !== c.id) : sel.length < size ? [...sel, c.id] : sel; };
  async function manual() {
    if (working || sel.length !== size) return;
    working = true;
    const r = await call('fusion_do', sel, page);
    working = false;
    if (!r.ok) return r.expired ? undefined : toast(r.error || 'Fusion impossible.', 'error');
    toast(r.success ? `Réussie : ${r.card ? r.card.name : name(r.to)}` : 'Ratée : les cartes sont perdues.', r.success ? 'info' : 'error', 7000);
    if (r.me) { app.me = { ...app.me, ...r.me }; app.meAt = Date.now(); }
    if (r.card) openCard(r.card);
    if (r.state && r.state.rank) show(r.state); else cache = null;
    sel = []; collectionChanged(); refreshMe();
  }
</script>

<header class="ph">
  <h2>Fusion</h2>
  <span class="sp"></span>
  <button class="icon-btn" aria-label="Règles et chances de réussite" onclick={() => (help = true)}><Icon name="help" /></button>
</header>

<div class="pb stack">
  {#if failed}
    <p class="muted">{failed}</p>
    <button class="btn small" onclick={() => load(null)}>Réessayer</button>
  {:else if running || (job && job.reason)}
    <h3 class="serif">{running ? 'Fusion en cours' : 'Fusion terminée'}</h3>
    <div class="meter"><i style:width="{job.goal ? (job.fusions / job.goal) * 100 : 0}%"></i></div>
    <p class="muted num">{fmt(job.fusions)} sur {fmt(job.goal)} fusions</p>
    <dl class="facts tally">
      <div><dt>Réussies</dt><dd class="ok">{fmt(job.won)}</dd></div>
      <div><dt>Ratées</dt><dd class="ko">{fmt(job.lost)}</dd></div>
      <div><dt>Cartes utilisées</dt><dd>{fmt(job.used)}</dd></div>
      <div><dt>Nouvelles</dt><dd>{fmt(job.new)}</dd></div>
    </dl>
    {#if job.last}<p class="muted">Dernière carte : <b style:color={color(job.last.rarity)}>{job.last.name}</b></p>{/if}
    {#if running}
      <p class="muted fine">Tu peux changer d'écran, mais garde l'appli ouverte : le lot s'arrête si elle ne répond plus.</p>
      <button class="btn block stop" onclick={halt}>Arrêter</button>
    {:else}
      <p>{job.error ? `Arrêté : ${job.error}` : reasons[job.reason] || ''}</p>
      <button class="btn primary block done" onclick={finish}>OK</button>
    {/if}
  {:else if !st}
    <div class="skeleton sk"></div>
  {:else if !recipe}
    <p class="muted">Rien à fusionner : ouvre des paquets pour avoir des cartes.</p>
  {:else}
    <div class="chips ranks" role="group" aria-label="Rang à fusionner">
      {#each st.recipes as x}
        <button class="chip" class:on={x.rank === rank} class:dim={x.avail < 2} style:--c={color(x.rank)} onclick={() => pick(x.rank)}>{name(x.rank)}<small class="num">{fmt(x.avail)}</small></button>
      {/each}
    </div>
    <h3 class="serif"><span style:color={color(rank)}>{name(rank)}</span> <em>→</em> <span style:color={color(recipe.to)}>{name(recipe.to)}</span></h3>
    <div class="pair">
      <label class="n">Cartes à fusionner<input class="field" type="number" inputmode="numeric" min={size} max={avail} step={size} bind:value={count} /></label>
      <label class="n">Par fusion<select class="sz" bind:value={size}><option value={3}>3 cartes</option><option value={2}>2 cartes</option></select></label>
    </div>
    <div class="chips quick">
      {#each [30, 150, 600] as n}{#if n <= avail}<button class="chip plain" onclick={() => setCount(n)}>{fmt(n)}</button>{/if}{/each}
      <button class="chip plain" onclick={() => setCount(avail)}>Tout</button>
    </div>
    <label class="check"><input type="checkbox" bind:checked={dups} />Doublons seulement</label>
    <p class="sum">{plural(fusions, 'fusion')}, {plural(consumed, 'carte')} utilisées, environ {minutes} min.
      <span class="muted">{dups ? 'Il te reste toujours un exemplaire de chaque carte.' : 'Tes cartes en un seul exemplaire peuvent partir.'} Une fusion ratée perd ses cartes.</span></p>
    <ConfirmButton variant="primary" block label="Lancer la fusion automatique" confirm={() => `Confirmer : fusionner ${fmt(consumed)} cartes ${name(rank).toLowerCase()}s`}
      disabled={working} {check} onconfirm={start} />

    <details class="hand">
      <summary>Choisir les cartes à la main</summary>
      {#if st.cards.length}
        <ConfirmButton block label={`Fusionner ${sel.length} sur ${size} cartes`} confirm={`Confirmer : ces ${size} cartes peuvent être perdues`} disabled={working || sel.length !== size} onconfirm={manual} />
        <div class="pick">
          {#each st.cards as c (c.id)}<Card card={c} width={150} picked={sel.includes(c.id)} onclick={() => toggle(c)} />{/each}
        </div>
        {#if st.pages > 1}
          <div class="pager">
            <button class="btn small" disabled={page < 1} onclick={() => load(rank, page - 1)}>Précédent</button>
            <span class="muted num">{page + 1} / {st.pages}</span>
            <button class="btn small" disabled={page >= st.pages - 1} onclick={() => load(rank, page + 1)}>Suivant</button>
          </div>
        {/if}
      {:else}
        <p class="muted">Aucune carte de ce rang à fusionner.</p>
      {/if}
    </details>
  {/if}
</div>

<Sheet open={help} onclose={() => (help = false)} title="Comment fonctionne la fusion">
  <div class="help">
    <p>Pose <b>2 ou 3 cartes du même rang</b> : le creuset tente d'en faire <b>une carte du rang au-dessus</b>, tirée au hasard. Si la fusion rate, <b>toutes les cartes posées sont perdues</b>, mais ta maîtrise grandit : chaque échec d'affilée ajoute des points de chance sur ce rang.</p>
    {#if st}
      <table>
        <thead><tr><th>Rang</th><th>3 cartes</th><th>2 cartes</th></tr></thead>
        <tbody>
          {#each st.recipes as x}
            <tr><td><span style:color={color(x.rank)}>{name(x.rank)}</span> → <span style:color={color(x.to)}>{name(x.to)}</span></td>
              <td class="num">{x.base} %{#if x.chance > x.base} <u>+{x.chance - x.base}</u>{/if}</td>
              <td class="num">{x.base2} %{#if x.chance2 > x.base2} <u>+{x.chance2 - x.base2}</u>{/if}</td></tr>
          {/each}
        </tbody>
      </table>
      <p class="muted">Chaque échec ajoute {st.bonus} points (à 3 cartes) ou {st.bonus2} points (à 2 cartes) à la tentative suivante sur le même rang.</p>
    {/if}
    <ul>
      <li>Les cartes verrouillées, chromatiques ou exclusives ne se fusionnent pas et n'apparaissent pas ici.</li>
      <li>Les légendaires ne se fusionnent pas ; les mythiques ne se trouvent que dans les paquets.</li>
      <li>Les cartes consommées comptent comme recyclées pour les défis de recyclage.</li>
      <li><b>Fusion automatique</b> : une fusion à la fois, à la suite, jusqu'au nombre de cartes choisi. Elle s'arrête si tu l'arrêtes, s'il n'y a plus de cartes éligibles ou à la moindre erreur. Avec « Doublons seulement », seuls les exemplaires en trop sont utilisés.</li>
    </ul>
  </div>
</Sheet>

<style>
  h3 { font-size: 19px; } h3 em { font-style: normal; color: var(--faint); }
  .sk { height: 200px; }
  .dim { opacity: .5; }
  .pair { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .n { display: grid; gap: 4px; min-width: 0; font-size: 12.5px; color: var(--muted); }
  .n input, .n select { width: 100%; min-width: 0; }
  .sum { font-size: 13.5px; line-height: 1.5; }
  .ok { color: var(--good); } .ko { color: var(--bad); }
  .hand summary { cursor: pointer; padding: 6px 0; color: var(--ivory); font-size: 13.5px; }
  .pick { display: grid; grid-template-columns: repeat(auto-fill, minmax(88px, 1fr)); gap: 8px; margin: 10px 0; }
  .pager { display: flex; align-items: center; justify-content: center; gap: 12px; }
  .help { display: grid; gap: 14px; font-size: 14.5px; line-height: 1.5; }
  .help table { width: 100%; border-collapse: collapse; } .help th { text-align: left; color: var(--muted); font-weight: 500; font-size: 12.5px; }
  .help td, .help th { padding: 7px 4px; border-bottom: 1px solid var(--line); } .help u { color: var(--gold); text-decoration: none; }
  .help ul { display: grid; gap: 8px; padding-left: 18px; } .help .muted { font-size: 13px; }
</style>
