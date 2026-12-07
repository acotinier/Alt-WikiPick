<script>
  // La collection sur une page : les filtres à gauche, les cartes au centre (seule cette liste défile, en défilement virtuel),
  // l'atelier de fusion à droite. Sur un écran moins large, l'atelier et les filtres passent dans une fenêtre.
  import { MediaQuery } from 'svelte/reactivity';
  import { call } from '../lib/api.js';
  import { debounce, fmt, plural, rarityRank, color, EXCLUSIVE } from '../lib/format.js';
  import { app, coll, collectionChanged, hidden, openCard, run, setHidden, setLocks, setTagMany, toast, ui } from '../lib/store.svelte.js';
  import { fz } from '../lib/fusion.svelte.js';
  import Albums from '../parts/Albums.svelte';
  import Fusion from '../parts/Fusion.svelte';
  import Wishlist from '../parts/Wishlist.svelte';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Empty from '../ui/Empty.svelte';
  import Icon from '../ui/Icon.svelte';
  import Sheet from '../ui/Sheet.svelte';
  import VirtualGrid from '../ui/VirtualGrid.svelte';

  const side = new MediaQuery('min-width: 1000px'), third = new MediaQuery('min-width: 1280px');
  let q = $state(''), typed = $state(''), sort = $state('rarity'), tag = $state(''), dups = $state(false), rars = $state([]), filters = $state(false), showHidden = $state(false), hideExcl = $state(false);
  let selecting = $state(false), sel = $state(new Set()), tagSheet = $state(false), workshop = $state(false), wishes = $state(false), albumIds = $state.raw(null);
  const setQ = debounce((v) => (q = v.trim().toLowerCase()), 160);

  call('prefs_get').then((r) => { if (r && r.ok) { if (['rarity', 'reads', 'name', 'copies', 'recent'].includes(r.prefs.collection_sort)) sort = r.prefs.collection_sort; hideExcl = r.prefs.hide_exclusive === true; } });
  const setHideExcl = (v) => { hideExcl = v; call('prefs_set', 'hide_exclusive', v); };
  const changeSort = (v) => { sort = v; call('prefs_set', 'collection_sort', v); };

  const perRarity = $derived.by(() => { const m = {}; for (const c of coll.cards) m[c.rarity] = (m[c.rarity] || 0) + 1; return m; });
  const present = $derived(Object.keys(perRarity).sort((a, b) => rarityRank(a) - rarityRank(b)));
  // date d'obtention : le dernier exemplaire reçu (les identifiants d'exemplaires croissent avec le temps, quelle que soit la source :
  // paquet, échange, achat, fusion, récompense). Calculé une fois par carte.
  const lastId = (() => { const m = new WeakMap(); return (c) => { let v = m.get(c); if (v === undefined) { v = 0; for (const i of c.ids || []) if (i > v) v = i; m.set(c, v); } return v; }; })();
  const SORTS = {
    recent: (a, b) => lastId(b) - lastId(a) || rarityRank(a.rarity) - rarityRank(b.rarity),
    reads: (a, b) => b.reads - a.reads,
    rarity: (a, b) => rarityRank(a.rarity) - rarityRank(b.rarity) || Number(b.shiny) - Number(a.shiny) || b.reads - a.reads,
    name: (a, b) => a.name.localeCompare(b.name, 'fr'),
    copies: (a, b) => b.copies - a.copies || b.reads - a.reads,
  };
  const list = $derived.by(() => {
    const out = coll.cards.filter((c) => (!rars.length || rars.includes(c.rarity)) && (!q || c.name.toLowerCase().includes(q) || c.desc.toLowerCase().includes(q))
      && (!tag || (c.tags || []).map(String).includes(tag)) && (!dups || c.copies > 1) && hidden.set.has(c.cid) === showHidden && (showHidden || !(hideExcl && EXCLUSIVE.includes(c.rarity))));
    return out.sort(SORTS[sort]);
  });
  const toggle = (r) => (rars = rars.includes(r) ? rars.filter((x) => x !== r) : [...rars, r]);
  const active = $derived((tag ? 1 : 0) + (dups ? 1 : 0) + (showHidden ? 1 : 0) + (hideExcl ? 1 : 0) + (sort !== 'rarity' ? 1 : 0));

  // ---- sélection multiple : verrouiller, étiqueter ou masquer en masse (au plus 500 à la fois vers le jeu, le reste par paquets) ----
  const chunks = (arr, n = 500) => Array.from({ length: Math.ceil(arr.length / n) }, (_, i) => arr.slice(i * n, i * n + n));
  const chosen = $derived(coll.cards.filter((c) => sel.has(c.cid)));
  const freeIds = $derived(chosen.flatMap((c) => c.free_ids || []));
  const lockedIds = $derived(chosen.flatMap((c) => c.locked_ids || []));
  const pick = (c) => { const s = new Set(sel); if (s.has(c.cid)) s.delete(c.cid); else s.add(c.cid); sel = s; };
  const endSel = () => { selecting = false; sel = new Set(); tagSheet = false; };
  const selectList = () => (sel = new Set(list.map((c) => c.cid)));
  const selectDups = () => (sel = new Set(list.filter((c) => c.copies > 1).map((c) => c.cid)));
  async function lockAll(on) {
    const ids = on ? freeIds : lockedIds, done = [];
    if (!ids.length) return toast(on ? 'Ces cartes sont déjà verrouillées.' : "Aucune de ces cartes n'est verrouillée.", 'error');
    await run(async () => { for (const part of chunks(ids)) { const r = await call('cards_lock', part, on); if (!r.ok) return r; done.push(...r.ids); } return { ok: true }; },
      () => { toast(done.length ? `${plural(done.length, on ? 'exemplaire verrouillé' : 'exemplaire déverrouillé', on ? 'exemplaires verrouillés' : 'exemplaires déverrouillés')}.` : 'Rien à changer : les cartes exclusives n’ont pas de cadenas.', done.length ? 'good' : 'error'); });
    if (done.length) { setLocks(done, on); collectionChanged(); }
  }
  // un exemplaire de chaque carte choisie (le jeu en accepte 200 d'un coup)
  const toAlbum = () => { const ids = chosen.map((c) => c.ids?.[0]).filter(Boolean); if (ids.length > 200) return toast('200 cartes au plus à la fois pour un album.', 'error'); albumIds = ids; };
  const portent = (tid) => chosen.filter((c) => (c.tags || []).includes(tid)).length;
  async function tagAll(t) {
    const pose = portent(t.id) !== chosen.length, cids = [...sel], done = [];
    await run(async () => { for (const part of chunks(cids)) { const r = await call('cards_tag', part, t.id, pose); if (!r.ok) return r; done.push(...r.cids); } return { ok: true }; },
      () => toast(`« ${t.name} » ${pose ? 'posée sur' : 'retirée de'} ${plural(done.length, 'carte')}.`, 'good'));
    if (done.length) setTagMany(done, t.id, pose);
  }
  async function hideSel(on = true) {
    const cids = [...sel];
    await run(async () => { let r; for (const part of chunks(cids)) { r = await call('hidden_set', part, on); if (!r.ok) return r; } return r; },
      (r) => { setHidden(r.list); toast(on ? `${plural(cids.length, 'carte masquée', 'cartes masquées')} : retrouve-les avec « Seulement les cartes masquées ».` : `${plural(cids.length, 'carte réaffichée', 'cartes réaffichées')} dans ta collection.`, 'good'); sel = new Set(); });
  }
</script>

{#snippet search()}
  <label class="search"><Icon name="search" /><input type="search" placeholder="Rechercher une carte" autocomplete="off" bind:value={typed} oninput={() => setQ(typed)} /></label>
{/snippet}

{#snippet rarities()}
  <div class="chips rar" role="group" aria-label="Raretés">
    {#each present as r}<button class="chip" class:on={rars.includes(r)} style:--c={color(r)} onclick={() => toggle(r)}>{app.names[r] || r}<small class="num">{fmt(perRarity[r])}</small></button>{/each}
  </div>
{/snippet}

{#snippet options()}
  <label class="opt">Trier par
    <select class="sort" value={sort} onchange={(e) => changeSort(e.target.value)}>
      <option value="rarity">Rareté</option><option value="recent">Date d'obtention</option><option value="reads">Lectures</option><option value="name">Nom</option><option value="copies">Exemplaires</option>
    </select>
  </label>
  <label class="opt">Étiquette
    <select bind:value={tag}><option value="">Toutes</option>{#each coll.tags as t}<option value={String(t.id)}>{t.name}</option>{/each}</select>
  </label>
  <label class="check"><input type="checkbox" class="dups" bind:checked={dups} />Doublons seulement</label>
  <label class="check"><input type="checkbox" checked={hideExcl} onchange={(e) => setHideExcl(e.target.checked)} />Masquer les cartes exclusives</label>
  <label class="check"><input type="checkbox" bind:checked={showHidden} />Seulement les cartes masquées ({hidden.list.length})</label>
{/snippet}

{#snippet tools()}
  <button class="btn block wishb" onclick={() => { filters = false; wishes = true; }}><Icon name="star" />Mes souhaits</button>
  <button class="btn block tagsb" onclick={() => { filters = false; ui.tags = true; }}>Gérer mes étiquettes</button>
  <button class="btn block trashb" onclick={() => { filters = false; ui.menu = 'trash'; }}><Icon name="trash" />Corbeille</button>
{/snippet}

<div class="board coll" class:selecting>
  {#if side.current}
    <aside class="panel">
      <div class="pb stack filters">
        {@render search()}
        {@render rarities()}
        {@render options()}
        {@render tools()}
      </div>
    </aside>
  {/if}

  <section class="panel main">
    {#if !side.current}
      <div class="mhead">
        <div class="bar">{@render search()}<button class="btn filt" onclick={() => (filters = true)} aria-label="Filtres et tri"><Icon name="list" />{#if active}<i class="badge">{active}</i>{/if}</button></div>
        {@render rarities()}
      </div>
    {/if}
    <header class="ph">
      <h2 class="total">{coll.loaded ? plural(list.length, 'carte') : 'Chargement…'}</h2>
      {#if coll.loading && coll.loaded}<Icon name="refresh" />{/if}
      <span class="sp"></span>
      <button class="btn small selb" class:primary={selecting} onclick={() => (selecting ? endSel() : (selecting = true))} aria-pressed={selecting}><Icon name="check" />{selecting ? 'Terminer' : 'Sélectionner'}</button>
      {#if !third.current}<button class="btn small fuseb" onclick={() => (workshop = true)}>Fusion{#if fz.job?.running}<i class="badge">en cours</i>{/if}</button>{/if}
    </header>
    <div class="pb">
      {#if !coll.loaded}
        <div class="grid">{#each Array(12) as _}<div class="skeleton sk"></div>{/each}</div>
      {:else if !list.length}
        <Empty title="Aucune carte" text={coll.cards.length ? 'Aucune carte ne correspond à ces filtres.' : 'Ouvre quelques paquets pour commencer ta collection.'} />
      {:else}
        <VirtualGrid items={list} key={(c) => c.cid + (c.shiny ? '*' : '')} resetKey={`${q}|${sort}|${tag}|${dups}|${showHidden}|${hideExcl}|${rars.join()}`}>
          {#snippet item(c)}<Card card={c} picked={selecting && sel.has(c.cid)} onclick={() => (selecting ? pick(c) : openCard(c))} />{/snippet}
        </VirtualGrid>
      {/if}
    </div>
    {#if selecting}
      <div class="pf selbar" role="toolbar" aria-label="Sélection de cartes">
        <div class="sinfo"><b class="num">{fmt(sel.size)}</b> {sel.size > 1 ? 'cartes sélectionnées' : 'carte sélectionnée'}<small>{sel.size ? `${plural(freeIds.length, 'exemplaire libre', 'exemplaires libres')}, ${plural(lockedIds.length, 'verrouillé', 'verrouillés')}` : 'Touche des cartes pour les choisir'}</small></div>
        <div class="spick"><button class="link" onclick={selectList}>Toute la liste ({fmt(list.length)})</button><button class="link" onclick={selectDups}>Les doublons</button><button class="link" disabled={!sel.size} onclick={() => (sel = new Set())}>Aucune</button></div>
        <div class="row">
          <button class="btn small" disabled={!sel.size} onclick={() => (tagSheet = true)}>Étiqueter</button>
          <button class="btn small toalbum" disabled={!sel.size} onclick={toAlbum}>Dans un album</button>
          <ConfirmButton small label="Verrouiller" confirm="Confirmer" disabled={!sel.size} onconfirm={() => lockAll(true)} />
          <ConfirmButton small label="Déverrouiller" confirm="Confirmer" disabled={!sel.size} onconfirm={() => lockAll(false)} />
          <button class="btn small" disabled={!sel.size} onclick={() => hideSel(!showHidden)}>{showHidden ? 'Réafficher' : 'Masquer'}</button>
        </div>
      </div>
    {/if}
  </section>

  {#if third.current}<section class="panel fusion"><Fusion /></section>{/if}
</div>

<Sheet open={workshop && !third.current} onclose={() => (workshop = false)} title="Atelier">
  <div class="panel fusion"><Fusion /></div>
</Sheet>

<Sheet open={wishes} onclose={() => (wishes = false)} title="Mes souhaits" wide><Wishlist /></Sheet>

<Sheet open={!!albumIds} onclose={() => (albumIds = null)} title="Coller dans un album">
  <Albums ids={albumIds} onfilled={() => { albumIds = null; sel = new Set(); }} />
</Sheet>

<Sheet open={tagSheet} onclose={() => (tagSheet = false)} title={`Étiqueter ${plural(sel.size, 'carte')}`}>
  {#if coll.tags.length}
    <p class="muted">Touche une étiquette : si toutes les cartes l'ont déjà, elle est retirée de toutes ; sinon elle est posée sur toutes.</p>
    <div class="tgs">{#each coll.tags as t (t.id)}
      <button class="tg" class:all={portent(t.id) === chosen.length && chosen.length > 0} style:--t={t.color} onclick={() => tagAll(t)}>{portent(t.id) === chosen.length ? '✓ ' : ''}{t.name}<small class="num">{portent(t.id)}/{chosen.length}</small></button>
    {/each}</div>
  {:else}<p class="muted">Tu n'as pas encore d'étiquette.</p>{/if}
  <button class="btn block" style="margin-top:14px" onclick={() => { tagSheet = false; ui.tags = true; }}>Gérer mes étiquettes</button>
</Sheet>

<Sheet open={filters && !side.current} onclose={() => (filters = false)} title="Filtres et tri">
  <div class="form">
    {@render options()}
    {@render tools()}
    <button class="btn primary block" onclick={() => (filters = false)}>Voir {plural(list.length, 'carte')}</button>
  </div>
</Sheet>

<style>
  .filters { align-content: start; }
  .opt { display: grid; gap: 4px; font-size: 12.5px; color: var(--muted); }
  .form { display: grid; gap: 12px; }
  .rar small { margin-left: auto; }
  .mhead { display: grid; gap: 8px; padding: 10px 10px 0; }
  .bar { display: flex; gap: 8px; } .bar :global(.search) { flex: 1; }
  .filt { position: relative; width: 40px; padding: 0; }
  .filt .badge { position: absolute; top: -6px; right: -6px; }
  .total { font-size: 17px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; }
  .sk { aspect-ratio: 5 / 7; border-radius: 13px; }
  .selbar { display: grid; gap: 8px; background: var(--ink-1); }
  .sinfo { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; } .sinfo b { font: 600 20px var(--serif); color: var(--ivory); } .sinfo small { color: var(--muted); font-size: 12.5px; }
  .spick { display: flex; gap: 14px; flex-wrap: wrap; font-size: 13px; } .spick button:disabled { opacity: .4; cursor: default; }
  .tgs { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
  .tg { display: inline-flex; align-items: center; gap: 8px; min-height: 36px; padding: 0 14px; color: var(--text); font: 500 14px var(--sans); cursor: pointer; background: color-mix(in srgb, var(--t) 22%, transparent); border: 1px solid color-mix(in srgb, var(--t) 60%, transparent); border-radius: 99px; }
  .tg.all { background: var(--t); color: #0b0b0b; } .tg small { opacity: .8; font-size: 12px; }

  /* téléphone : la page défile, la barre de sélection reste au-dessus des onglets */
  @media (max-width: 999px) {
    .selecting .main { padding-bottom: 170px; }
    .selbar { position: fixed; z-index: 25; left: 8px; right: 8px; bottom: calc(var(--nav) + var(--sab) + 6px); border: 1px solid var(--line-3); border-radius: var(--rad-l); box-shadow: var(--sh-3); }
  }
  @media (min-width: 1000px) {
    .coll { grid-template-columns: 232px minmax(0, 1fr); }
    .filters .rar { display: grid; } .filters .rar :global(.chip) { border-radius: var(--rad-s); }
  }
  @media (min-width: 1280px) { .coll { grid-template-columns: 232px minmax(0, 1fr) 316px; } }
</style>
