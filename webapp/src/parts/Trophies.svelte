<script>
  // Les trophées : les catégories choisies pour la semaine (leurs paliers se récupèrent), les autres, et le titre à afficher.
  // Choisir une catégorie tient jusqu'à la fin de la semaine : double confirmation. Le serveur revérifie tout.
  import { call } from '../lib/api.js';
  import { fmt, plural } from '../lib/format.js';
  import { collectionChanged, refreshMe, run, toast, ui } from '../lib/store.svelte.js';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Icon from '../ui/Icon.svelte';

  let t = $state.raw(null), err = $state(''), all = $state(false);
  const load = () => call('trophies_get').then((r) => { if (r.ok) t = r.trophies; else if (!t) err = r.error || 'Trophées indisponibles.'; });
  load();

  const fav = $derived(new Set(t?.favorites || []));
  const sorted = $derived(t ? [...t.families].sort((a, b) => Number(b.chosen) - Number(a.chosen) || Number(fav.has(b.code)) - Number(fav.has(a.code)) || b.ready - a.ready) : []);
  const shown = $derived(all ? sorted : sorted.slice(0, 12));
  const nextTier = (f) => f.tiers.find((x) => !x.taken);
  const gains = (f) => (nextTier(f)?.rewards || []).map((r) => r.label).filter(Boolean).join(', ');
  const pct = (f) => (f.next ? Math.min(100, (100 * f.n) / f.next) : 100);

  const apply = (state) => { if (state.families.length) t = state; else load(); };
  const take = (f) => run(() => call('trophy_take', `${f.code}:tout`), (r) => {
    apply(r.trophies);
    if (r.cards.length) ui.haul = { title: f.name, cards: r.cards };
    else if (r.card) ui.haul = { title: f.name, cards: [r.card] };
    else toast(`${f.name} : récompenses récupérées.`, 'good');
    refreshMe(); collectionChanged();
  });
  const choose = (f) => run(() => call('trophy_choose', [f.code]), (r) => { apply(r.trophies); toast(`${f.name} choisie pour la semaine.`, 'good'); });
  const star = (f) => run(() => call('trophy_favorite', f.code, !fav.has(f.code)), (r) => {
    t = { ...t, favorites: r.on ? [...t.favorites, f.code] : t.favorites.filter((c) => c !== f.code) };
  });
  const wear = (code) => run(() => call('trophy_title', code || null), (r) => { t = { ...t, title: t.titles.find((x) => x.code === r.code) || null }; toast(r.code ? 'Titre affiché sur ton profil.' : 'Titre retiré.', 'good'); });
</script>

<header class="ph">
  <h2>Trophées</h2>
  {#if t?.ready}<span class="count">{plural(t.ready, 'récompense prête', 'récompenses prêtes')}</span>{/if}
  <span class="sp"></span>
  {#if t?.titles.length}
    <select class="titles" aria-label="Titre affiché sur ton profil" value={t.title?.code || ''} onchange={(e) => wear(e.target.value)}>
      <option value="">Sans titre</option>{#each t.titles as x}<option value={x.code}>{x.emoji} {x.title}</option>{/each}
    </select>
  {/if}
</header>
<div class="pb">
  {#if err}<p class="muted">{err}</p>
  {:else if !t}<div class="skeleton" style="height:120px"></div>
  {:else}
    <p class="muted fine">{plural(t.week.chosen.length, 'catégorie choisie', 'catégories choisies')} sur {t.week.max} cette semaine{t.week.left ? `, encore ${t.week.left} à choisir` : ''}.{t.week.remaining ? ` ${t.week.remaining}` : ''}</p>
    <div class="list">
      {#each shown as f (f.code)}
        <div class="fam" class:ready={f.chosen && f.ready > 0} style:--f={f.color || 'var(--ivory)'}>
          <span class="em" aria-hidden="true">{f.emoji}</span>
          <div class="tx"><b>{f.name}{#if f.chosen}<span class="pill good">choisie</span>{/if}</b>
            <div class="meter"><i style:width="{pct(f)}%"></i></div>
            <small class="muted num">{fmt(f.n)}{f.next ? ` / ${fmt(f.next)}` : ''}{gains(f) ? ` · ${gains(f)}` : ''}</small></div>
          <div class="side">
            <button class="star" class:on={fav.has(f.code)} aria-pressed={fav.has(f.code)} aria-label="Catégorie préférée : {f.name}" onclick={() => star(f)}><Icon name="star" /></button>
            {#if f.chosen && f.ready > 0}<button class="btn gold small takeb" onclick={() => take(f)}>Récupérer ({f.ready})</button>
            {:else if !f.chosen && t.week.left > 0}<ConfirmButton small label="Choisir" confirm="Pour la semaine ?" onconfirm={() => choose(f)} />{/if}
          </div>
        </div>
      {/each}
    </div>
    {#if sorted.length > shown.length}<button class="btn block" style="margin-top:8px" onclick={() => (all = true)}>Voir les {sorted.length} catégories</button>{/if}
  {/if}
</div>

<style>
  .titles { width: auto; max-width: 180px; min-height: 30px; font-size: 12.5px; }
  .fine { margin-bottom: 8px; }
  .fam { display: flex; align-items: center; gap: 10px; padding: 7px 10px; background: var(--ink-2); border: 1px solid var(--line); border-left: 3px solid var(--f); border-radius: var(--rad-m); }
  .fam.ready { border-color: var(--gold); border-left-color: var(--f); }
  .em { font-size: 18px; }
  .tx { display: grid; gap: 3px; flex: 1; min-width: 0; } .tx b { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13.5px; } .tx small { font-size: 12px; overflow-wrap: anywhere; }
  .side { display: flex; align-items: center; gap: 6px; }
  .star { display: grid; place-items: center; width: 30px; height: 30px; padding: 0; font-size: 15px; color: var(--faint); background: none; border: 0; cursor: pointer; }
  .star.on { color: var(--gold); } .star.on :global(.i) { fill: currentColor; }
</style>
