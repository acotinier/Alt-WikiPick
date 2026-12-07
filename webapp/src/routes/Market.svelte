<script>
  // Le marché sur une page : les enchères (recherche, tri et raretés côté site) à gauche, tes ventes, tes mises et tes échanges
  // à droite. Les prix bougent en direct. Miser = deux pressions. Le flux du marché n'est demandé que pendant que la page est ouverte.
  import { MediaQuery } from 'svelte/reactivity';
  import { call } from '../lib/api.js';
  import { clock, color, debounce, fmt, plural } from '../lib/format.js';
  import { app, collectionChanged, nowSrv, on, openCard, refreshMeSoon, run, setSkew, toast } from '../lib/store.svelte.js';
  import { tick } from '../lib/ticker.svelte.js';
  import Trades from '../parts/Trades.svelte';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Empty from '../ui/Empty.svelte';
  import Icon from '../ui/Icon.svelte';
  import Lot from '../ui/Lot.svelte';
  import Sheet from '../ui/Sheet.svelte';

  const SORTS = [['fin', 'Fin proche'], ['rarete', 'Rareté'], ['prixbas', 'Prix croissant'], ['prix', 'Prix décroissant'], ['mises', 'Nombre de mises']];
  const RAR = ['M', 'L', 'UR', 'SR', 'R', 'PC', 'C'];
  const side = new MediaQuery('min-width: 1000px');

  let q = $state(''), typed = $state(''), sort = $state('fin'), rars = $state([]), items = $state.raw([]), page = $state(0), pages = $state(1), total = $state(0);
  let loading = $state(false), seq = 0, priceEdit = $state({}), view = $state('grid');
  let mine = $state.raw([]), bidding = $state.raw([]), openMine = $state(false);
  let hist = $state(null), histScope = $state('purchases'); // historique : acheté ou vendu
  const setQ = debounce((v) => (q = v.trim()), 350);
  const more = $derived(page + 1 < pages);
  call('prefs_get').then((r) => { if (r && r.ok && r.prefs.market_view === 'list') view = 'list'; });
  const setView = (v) => { view = v; call('prefs_set', 'market_view', v); };

  // le flux ne transmet les enchères que pendant que le marché est à l'écran
  $effect(() => { call('stream_watch_market', true); return () => { call('stream_watch_market', false); }; });

  async function load(reset = true) {
    const me = ++seq;
    loading = true;
    if (reset) { items = []; page = 0; }
    const r = await call('load_market', 'live', reset ? 0 : page + 1, q, rars, sort, '');
    if (me !== seq) return;
    loading = false;
    if (!r.ok) { if (!r.expired) toast(r.error || 'Marché indisponible', 'error'); return; }
    setSkew(r.now);
    items = reset ? r.items : items.concat(r.items.filter((x) => !items.some((y) => y.id === x.id)));
    page = r.page; pages = r.pages; total = r.total;
  }
  // un autre filtre : on relit (une seule demande compte, les plus anciennes sont ignorées)
  $effect(() => { q; sort; rars; load(true); });

  async function loadOwn(scope) {
    const r = await call('load_market', scope, 0, '', [], 'fin', '');
    if (!r.ok) return;
    setSkew(r.now);
    if (scope === 'mine') mine = r.items; else bidding = r.items;
  }
  loadOwn('mine'); loadOwn('bidding');

  async function showHistory(scope = histScope) {
    histScope = scope; hist = { items: null };
    const r = await call('load_market', scope, 0, '', [], 'fin', '');
    if (r.ok) hist = r; else { hist = null; if (!r.expired) toast(r.error || 'Historique indisponible', 'error'); }
  }

  const find = (id) => items.find((x) => x.id === id) || mine.find((x) => x.id === id) || bidding.find((x) => x.id === id);
  const upd = (id, patch) => {
    const apply = (list) => (list.some((a) => a.id === id) ? list.map((a) => (a.id === id ? { ...a, ...patch } : a)) : list);
    items = apply(items); mine = apply(mine); bidding = apply(bidding);
  };
  const drop = (id) => { items = items.filter((x) => x.id !== id); mine = mine.filter((x) => x.id !== id); };
  async function sync(id) { // relit CETTE enchère : une mise a pu passer avant la nôtre
    const r = await call('auction_get', id);
    if (r.ok && r.auction && r.auction.id) { const n = r.auction; upd(id, { price: n.price, leader: n.leader, min: n.min, bids: n.bids, leading: n.leading, ends_at: n.ends_at, status: n.status }); }
  }
  const off = on('auction', (d) => {
    const a = find(d.id), me = app.me && app.me.id;
    if (!a) return;
    if (d.what === 'bid') upd(a.id, { price: Number(d.price) || a.price, leader: d.leader ?? a.leader, min: Number(d.min) || a.min, ends_at: Number(d.endsAt) || a.ends_at, bids: a.bids + 1, leading: d.leaderId === me });
    else if (d.what === 'end') {
      upd(a.id, { status: d.sold ? 'sold' : 'unsold', price: d.price ? Number(d.price) : a.price, leading: !!d.sold && d.winnerId === me, leader: d.sold ? a.leader : '' });
      if (d.sold && d.winnerId === me) collectionChanged();
      setTimeout(() => { if (items.some((x) => x.id === a.id)) { items = items.filter((x) => x.id !== a.id); total = Math.max(0, total - 1); } }, 8000); // une enchère terminée quitte le marché
    } else if (d.what === 'cancel') upd(a.id, { status: 'cancelled' });
    else if (d.what === 'prix') upd(a.id, { price: Number(d.price) || a.price, min: Number(d.min) || a.min });
  });
  $effect(() => off);

  const bid = (a) => run(() => call('bid', a.id, a.min), async (r) => { toast(r.extended ? 'Mise placée ! Le chrono repart à 1 minute.' : 'Mise placée : tu es en tête.', 'good'); refreshMeSoon(); await sync(a.id); loadOwn('bidding'); });
  const cancel = (a) => run(() => call('auction_cancel', a.id), () => { toast('Enchère annulée : la carte revient dans ta collection.', 'good'); drop(a.id); collectionChanged(); });
  const reprice = (a) => { const v = Math.floor(Number(priceEdit[a.id])); return run(() => call('auction_price', a.id, v), () => { toast(`Mise de départ changée : ${fmt(v)} Wikiki.`, 'good'); sync(a.id); }); };

  const secs = (a) => { void tick.now; return Math.max(0, Math.ceil(a.ends_at - nowSrv())); };
  const cardOf = (a) => (a.lot ? { ...(a.lot.cards[0] || {}), name: a.lot.name, copies: 1, desc: '' } : a.card);
  const open = (a) => openCard(a.card || a.lot.cards[0]);
  const stateOf = (a) => {
    if (a.status === 'cancelled') return 'Annulée';
    if (a.status !== 'live') return a.leader ? `Adjugé à ${a.leader}` : 'Terminé sans preneur';
    return a.mine ? (a.lot ? 'Ton lot' : 'Ta carte') : a.leading ? 'Tu es en tête' : '';
  };
  const who = (a) => (a.bids ? (a.status === 'live' ? 'en tête : ' : '') + (a.leader || a.seller) : 'par ' + a.seller);
  const day = (ts) => new Date(ts * 1000).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });

  let sentinel = $state(null), scroller = $state(null), lastMore = 0;
  $effect(() => {
    if (!sentinel) return;
    let t;
    const io = new IntersectionObserver((e) => {
      clearTimeout(t);
      if (e[0].isIntersecting) t = setTimeout(() => { if (!loading) { lastMore = Date.now(); load(false); } }, Math.max(0, 1200 - (Date.now() - lastMore)));
    }, { root: side.current ? scroller : null, rootMargin: '500px' });
    io.observe(sentinel);
    return () => { io.disconnect(); clearTimeout(t); };
  });
  const toggle = (r) => (rars = rars.includes(r) ? rars.filter((x) => x !== r) : [...rars, r]);
</script>

{#snippet acts(a)}
  {#if a.status === 'live'}
    {#if a.mine}
      <div class="acts"><ConfirmButton small variant="danger" label="Annuler la vente" confirm="Confirmer l'annulation" onconfirm={() => cancel(a)} />
        {#if !a.bids}<div class="pe"><input class="field" type="number" inputmode="numeric" min="1" placeholder={String(a.price)} bind:value={priceEdit[a.id]} aria-label="Nouveau prix de départ" />
          <ConfirmButton small label="Changer" check={() => (Math.floor(Number(priceEdit[a.id])) < 1 ? "Indique une mise de départ d'au moins 1 Wikiki." : '')} onconfirm={() => reprice(a)} /></div>{/if}</div>
    {:else if !a.leading && a.min > 0}
      <ConfirmButton small block variant="bid" label={`Miser ${fmt(a.min)}`} confirm={`Confirmer : miser ${fmt(a.min)} Wikiki`} onconfirm={() => bid(a)} />
    {/if}
  {/if}
{/snippet}

{#snippet timer(a)}
  {#if a.status !== 'live'}<span class="pill">Terminé</span>
  {:else}<span class="pill timer num" class:hot={secs(a) <= 15}>{secs(a) > 0 ? clock(secs(a)) : 'Clôture…'}</span>{/if}
{/snippet}

{#snippet row(a)}
  {@const c = cardOf(a)}
  <article class="lrow" class:fini={a.status !== 'live'} class:lead={a.leading}>
    <div class="th">{#if c}<Card card={c} mini onclick={() => open(a)} />{/if}</div>
    <div class="mid">
      <b class="nm serif">{c ? c.name : ''}</b>
      <small class="muted">{c ? app.names[c.rarity] || c.rarity : ''}{a.lot ? `, lot de ${plural(a.lot.n || a.lot.cards.length, 'carte')}` : ''}, {who(a)}</small>
      {#if stateOf(a)}<small class="st">{stateOf(a)}</small>{/if}
    </div>
    <div class="rt"><span class="price serif num"><Icon name="coin" />{fmt(a.price)}</span>{@render timer(a)}</div>
    {#if a.lot}<div class="la"><Lot lot={a.lot} row onopen={openCard} /></div>{/if}
    {#if a.status === 'live' && (a.mine || (!a.leading && a.min > 0))}<div class="la">{@render acts(a)}</div>{/if}
  </article>
{/snippet}

<div class="board market">
  <section class="panel main">
    <header class="ph filters">
      <label class="search"><Icon name="search" /><input type="search" placeholder="Rechercher une enchère" bind:value={typed} oninput={() => setQ(typed)} /></label>
      <select class="sort" aria-label="Trier" bind:value={sort}>{#each SORTS as [v, t]}<option value={v}>{t}</option>{/each}</select>
      <div class="chips" role="group" aria-label="Raretés">{#each RAR as r}<button class="chip" class:on={rars.includes(r)} style:--c={color(r)} onclick={() => toggle(r)}>{app.names[r] || r}</button>{/each}</div>
      <span class="sp"></span>
      <span class="count num">{loading && !items.length ? 'Chargement…' : `${fmt(items.length)} sur ${fmt(total)}`}</span>
      <div class="vw"><button class:on={view === 'grid'} aria-label="Vue en grille" aria-pressed={view === 'grid'} onclick={() => setView('grid')}><Icon name="grid" /></button><button class:on={view === 'list'} aria-label="Vue en liste" aria-pressed={view === 'list'} onclick={() => setView('list')}><Icon name="list" /></button></div>
    </header>
    <div class="pb" bind:this={scroller}>
      <div class={view === 'list' ? 'lrows wide' : 'grid'}>
        {#if loading && !items.length}
          {#each Array(8) as _}<div class="skeleton sk"></div>{/each}
        {:else}
          {#each items as a (a.id)}
            {#if view === 'list'}{@render row(a)}
            {:else}
              {@const c = cardOf(a)}
              <article class="offer" class:fini={a.status !== 'live'} class:lead={a.leading}>
                {#if a.lot}<Lot lot={a.lot} onopen={openCard} /><b class="lotname serif">{a.lot.name}</b>
                {:else if c}<Card card={c} onclick={() => open(a)} />{/if}
                <div class="deal">
                  <div><span class="price serif num"><Icon name="coin" />{fmt(a.price)}</span><small class="muted who">{who(a)}</small></div>
                  {@render timer(a)}
                </div>
                {#if stateOf(a)}<p class="st">{stateOf(a)}</p>{/if}
                {@render acts(a)}
              </article>
            {/if}
          {:else}
            <Empty title="Aucune enchère" text="Aucune enchère ne correspond." />
          {/each}
        {/if}
      </div>
      {#if more && !loading}<div bind:this={sentinel} class="sentinel"></div>{/if}
    </div>
  </section>

  <div class="aside">
    <section class="panel own">
      <header class="ph">
        <h2>Tes enchères</h2>
        {#if mine.length || bidding.length}<span class="count">{plural(mine.length, 'vente')}, {plural(bidding.length, 'mise')}</span>{/if}
        <span class="sp"></span>
        <button class="btn small ghost hist" onclick={() => showHistory()}>Historique</button>
        {#if !side.current}<button class="btn small unfold" aria-expanded={openMine} onclick={() => (openMine = !openMine)}>{openMine ? 'Replier' : 'Voir'}</button>{/if}
      </header>
      {#if side.current || openMine}
        <div class="pb">
          <h3 class="sec">En vente</h3>
          <div class="lrows sales">{#each mine as a (a.id)}{@render row(a)}{:else}<p class="muted">Rien en vente. Mets une carte aux enchères depuis sa fiche.</p>{/each}</div>
          <h3 class="sec">Tes mises</h3>
          <div class="lrows bids">{#each bidding as a (a.id)}{@render row(a)}{:else}<p class="muted">Aucune mise en cours.</p>{/each}</div>
        </div>
      {/if}
    </section>
    <section class="panel trades"><Trades compact={!side.current} /></section>
  </div>
</div>

<Sheet open={!!hist} onclose={() => (hist = null)} title="Historique du marché">
  {#if hist}
    <div class="row">
      <select class="scope" aria-label="Achats ou ventes" value={histScope} onchange={(e) => showHistory(e.target.value)}><option value="purchases">Ce que tu as acheté</option><option value="ventes">Ce que tu as vendu</option></select>
      {#if hist.items}<span class="muted num">{plural(hist.total, histScope === 'ventes' ? 'vente' : 'achat')}{hist.sum ? `, ${fmt(hist.sum)} Wikiki` : ''}</span>{/if}
    </div>
    {#if !hist.items}<div class="skeleton" style="height:160px;margin-top:10px"></div>
    {:else}
      <div class="lrows past">
        {#each hist.items as h, i (i)}
          {@const c = cardOf(h)}
          <article class="lrow">
            <div class="th">{#if c}<Card card={c} mini onclick={() => { hist = null; open(h); }} />{/if}</div>
            <div class="mid"><b class="nm serif">{c ? c.name : ''}</b><small class="muted">{h.sold ? 'Vendu à' : 'Acheté à'} {h.who}</small></div>
            <div class="rt"><span class="price serif num"><Icon name="coin" />{fmt(h.price)}</span><span class="pill">{day(h.ts)}</span></div>
            {#if h.lot}<div class="la"><Lot lot={h.lot} row onopen={(x) => { hist = null; openCard(x); }} /></div>{/if}
          </article>
        {:else}<Empty title="Rien pour l'instant" text="Les cartes remportées ou vendues aux enchères apparaîtront ici." />{/each}
      </div>
    {/if}
  {/if}
</Sheet>

<style>
  .market { align-items: start; }
  .aside { order: -1; display: grid; gap: var(--gap); min-width: 0; }
  .filters .search { flex: 1 1 200px; max-width: 320px; }
  .filters .sort { width: auto; flex: none; }
  .vw { display: flex; gap: 2px; }
  .vw button { display: grid; place-items: center; width: 34px; height: 30px; color: var(--muted); font-size: 16px; background: none; border: 1px solid transparent; border-radius: var(--rad-s); cursor: pointer; }
  .vw button.on { color: var(--text); background: var(--ink-3); border-color: var(--line); }
  .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 10px; }
  .sk { aspect-ratio: 5 / 9; border-radius: 13px; }
  .offer { display: grid; gap: 6px; align-content: start; min-width: 0; transition: opacity .35s; }
  .offer.fini { opacity: .55; }
  .lotname { font-size: 14px; line-height: 1.2; overflow-wrap: anywhere; }
  .deal { display: flex; justify-content: space-between; align-items: flex-start; gap: 6px; padding: 0 2px; }
  .price { display: inline-flex; align-items: center; gap: 5px; font-size: 17px; font-weight: 600; line-height: 1.1; } .price :global(.i) { color: var(--gold); font-size: 13px; }
  .who { display: block; overflow-wrap: anywhere; font-size: 12px; }
  .pill.hot { color: #fff; background: color-mix(in srgb, var(--bad) 30%, transparent); border-color: color-mix(in srgb, var(--bad) 60%, transparent); animation: hot 1s ease-in-out infinite; }
  @keyframes hot { 50% { box-shadow: 0 0 14px -2px var(--bad); } }
  .st { padding: 0 2px; font-size: 12.5px; font-weight: 600; color: var(--ivory); } .lead .st { color: var(--good); }
  .acts { display: grid; gap: 6px; } .pe { display: flex; gap: 6px; } .pe .field { min-height: 30px; padding: 0 8px; width: 0; flex: 1; }
  .lrows { display: grid; gap: 6px; align-content: start; }
  .lrow { display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; align-items: center; gap: 4px 10px; padding: 6px 8px; background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); transition: opacity .35s; }
  .lrow.fini { opacity: .55; } .lrow.lead { border-color: color-mix(in srgb, var(--good) 40%, transparent); }
  .mid { display: grid; min-width: 0; } .nm { font-size: 14.5px; line-height: 1.25; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .lrow small { font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .rt { display: grid; justify-items: end; gap: 3px; } .la { grid-column: 1 / -1; min-width: 0; }
  .past { margin-top: 10px; }
  .scope { width: auto; }
  .sentinel { height: 1px; }
  @media (min-width: 700px) { .grid { grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: 16px 12px; } }
  @media (min-width: 1000px) {
    .market { grid-template-columns: minmax(0, 1fr) 360px; align-items: stretch; }
    .aside { order: 0; grid-template-rows: minmax(0, 1fr) minmax(0, 1fr); min-height: 0; }
  }
  @media (min-width: 1500px) { .market { grid-template-columns: minmax(0, 1fr) 400px; } .lrows.wide { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
