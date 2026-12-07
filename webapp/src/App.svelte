<script>
  import { untrack } from 'svelte';
  // La charpente : une seule barre (les six pages, le portefeuille, la cloche, le compte), puis la page en cours, chargée à la demande.
  // Sur téléphone les six pages passent en bas de l'écran.
  import { SECTIONS, go, route, startRouter } from './lib/router.svelte.js';
  import { app, boot, refreshMe, toast, ui } from './lib/store.svelte.js';
  import { tick } from './lib/ticker.svelte.js';
  import { fz, resumeFusion } from './lib/fusion.svelte.js';
  import { pk, resumePacks } from './lib/packs.svelte.js';
  import { levelProgress, loadSeason, season, watchActivity } from './lib/season.svelte.js';
  import { clock, fmt } from './lib/format.js';
  import { rewardsReady } from './lib/rewards.js';
  import Icon from './ui/Icon.svelte';
  import Avatar from './ui/Avatar.svelte';
  import Toasts from './ui/Toasts.svelte';
  import Login from './routes/Login.svelte';
  import Haul from './parts/Haul.svelte';
  import AuctionSheet from './parts/AuctionSheet.svelte';
  import CardSheet from './parts/CardSheet.svelte';
  import Notifications from './parts/Notifications.svelte';
  import AccountMenu from './parts/AccountMenu.svelte';
  import TradeComposer from './parts/TradeComposer.svelte';
  import TagManager from './parts/TagManager.svelte';

  const VIEWS = {
    packs: () => import('./routes/Packs.svelte'),
    collection: () => import('./routes/Collection.svelte'),
    market: () => import('./routes/Market.svelte'),
    social: () => import('./routes/Social.svelte'),
    progress: () => import('./routes/Progress.svelte'),
    me: () => import('./routes/Me.svelte'),
    player: () => import('./routes/Player.svelte'),
  };

  const page = $derived(VIEWS[route.parts[0]] ? route.parts[0] : 'packs');
  const section = $derived(page === 'player' ? 'social' : page);
  const label = $derived((SECTIONS.find((s) => s.id === section) || SECTIONS[0]).label);

  let View = $state(null), loadId = 0;
  $effect(() => {
    const key = page, id = ++loadId;
    VIEWS[key]().then((m) => { if (id === loadId) View = m.default; });
  });

  // pastilles : ce qui attend une action, sans ouvrir chaque page pour le savoir
  const gc = $derived(app.rewards && app.rewards.guild_chat);
  const badge = $derived({
    packs: pk.running ? '•' : 0,
    collection: fz.job && fz.job.running ? '•' : 0,
    market: app.me?.trades || 0,
    social: (app.me?.unreadMsg || 0) + (app.me?.friendReq || 0) || (gc && gc.last > gc.seen ? '•' : 0),
    progress: rewardsReady(app) ? '!' : 0,
  });

  // compte à rebours du prochain paquet ; à zéro on relit le profil (au plus toutes les 5 s)
  let lastPoll = 0;
  const left = $derived(app.me && app.me.next != null ? Math.max(0, Math.ceil(app.me.next - (tick.now - app.meAt) / 1000)) : null);
  const full = $derived(!!app.me && (app.me.packReserve ?? app.me.packs ?? 0) >= (app.me.packMax ?? Infinity));
  $effect(() => {
    if (app.phase === 'app' && left === 0 && !full && Date.now() - Math.max(app.meAt, lastPoll) > 5000) { lastPoll = Date.now(); refreshMe(); }
  });

  // Une fois à l'arrivée, et rien d'autre : sans `untrack`, l'effet dépend aussi de ce que ces fonctions lisent (season.loading…)
  // et un Season Pass en échec était relu sans fin.
  $effect(() => { if (app.phase === 'app') untrack(() => { loadSeason(); watchActivity(); resumePacks(); resumeFusion(); }); });
  const RING = 2 * Math.PI * 17;
  const prog = $derived(levelProgress(season.d));
  const lvl = $derived((season.d && season.d.me.level) || (app.me && app.me.niveau) || 0);

  startRouter();
  boot();
  if (!location.hash) go('/packs', true);
  addEventListener('keydown', (e) => {
    if (app.phase !== 'app' || e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test((e.target || {}).tagName || '')) return;
    const i = '123456'.indexOf(e.key);
    if (i >= 0 && !ui.card) go('/' + SECTIONS[i].id);
  });
  addEventListener('offline', () => toast('Hors ligne : les données affichées peuvent être en retard.'));
</script>

{#if app.phase === 'boot'}
  <div class="boot"><span class="mono serif">W</span></div>
{:else if app.phase === 'login'}
  <Login />
{:else}
  <div class="shell">
    <header class="top">
      <button class="brand" onclick={() => go('/packs')} aria-label="Alt-WikiPick, accueil"><span class="mono serif">W</span><b class="serif">WikiPick</b></button>
      <nav class="nav" aria-label="Pages">
        {#each SECTIONS as s, i}
          <button class:on={section === s.id} onclick={() => go('/' + s.id)} aria-current={section === s.id ? 'page' : undefined} title={`${s.label} (touche ${i + 1})`}>
            <span class="ic"><Icon name={s.icon} />{#if badge[s.id]}<i class="dot" class:gold={badge[s.id] === '!'}>{badge[s.id] === '!' || badge[s.id] === '•' ? '' : badge[s.id]}</i>{/if}</span>
            <span class="tl" class:long={s.short}>{s.label}</span>{#if s.short}<span class="ts" aria-hidden="true">{s.short}</span>{/if}
          </button>
        {/each}
      </nav>
      <h1 class="sr">{label}</h1>
      <span class="sp"></span>
      {#if app.me}
        <div class="wallet" aria-label="Portefeuille">
          <span title="Wikiki"><Icon name="coin" /><b class="num">{fmt(app.me.coins)}</b></span>
          <button title="Paquets en réserve" onclick={() => go('/packs')}>
            <Icon name="pack" /><b class="num">{app.me.packs ?? 0}</b>{#if left != null}<small class="num">{full ? 'plein' : clock(left)}</small>{/if}
          </button>
        </div>
      {/if}
      <button class="icon-btn bell" aria-label="Notifications" onclick={() => (ui.bell = true)}>
        <Icon name="bell" />{#if app.me?.unread}<i class="badge red">{app.me.unread > 99 ? '99+' : app.me.unread}</i>{/if}
      </button>
      <button class="acc" aria-label={lvl ? `Compte, niveau ${lvl}` : 'Compte'} onclick={() => (ui.menu = true)}>
        <svg class="ring" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="17" class="t" /><circle cx="20" cy="20" r="17" class="p" stroke-dasharray={RING} stroke-dashoffset={RING * (1 - prog)} /></svg>
        <Avatar name={app.name || '?'} url={app.me?.avatar} size={28} />
        {#if lvl}<b class="lv num">{lvl}</b>{/if}
        <span class="live" class:down={app.live !== 'live'} title={app.live === 'live' ? 'En direct' : 'Hors direct : reconnexion…'}></span></button>
    </header>

    <main class="page">
      {#if View}<View />{:else}<div class="skeleton loading"></div>{/if}
    </main>
  </div>

  <CardSheet />
  <Notifications />
  <AccountMenu />
  <TradeComposer />
  <TagManager />
  <Haul />
  <AuctionSheet />
{/if}
<Toasts />

<style>
  .boot { min-height: 100dvh; display: grid; place-items: center; }
  .mono { display: grid; place-items: center; flex: none; width: 30px; height: 30px; border-radius: var(--rad-m); font: 700 18px/1 var(--serif); color: var(--on-ivory); background: var(--ivory); }
  .shell { min-height: 100dvh; padding-bottom: calc(var(--nav) + var(--sab)); }
  .top { position: sticky; top: 0; z-index: 20; display: flex; align-items: center; gap: 8px; height: calc(var(--top) + var(--sat)); padding: var(--sat) var(--gut) 0; background: var(--ink-1); border-bottom: 1px solid var(--line); }
  .brand { display: flex; align-items: center; gap: 9px; padding: 0; background: none; border: 0; cursor: pointer; }
  .brand b { display: none; font-size: 19px; }
  .page { min-width: 0; padding: var(--gut); }
  .loading { height: 240px; }
  .wallet { display: flex; align-items: center; height: 32px; background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); }
  .wallet > span, .wallet > button { display: inline-flex; align-items: center; gap: 5px; padding: 0 8px; height: 100%; background: none; border: 0; font-size: 13.5px; cursor: pointer; }
  .wallet > span { cursor: default; }
  .wallet > span + button { border-left: 1px solid var(--line); }
  .wallet :global(.i) { color: var(--muted); font-size: 15px; }
  .wallet > span :global(.i) { color: var(--gold); }
  .wallet small { color: var(--muted); font-size: 12px; }
  .bell .badge { position: absolute; top: 1px; right: 0; box-shadow: 0 0 0 2px var(--ink-1); font-size: 10px; line-height: 15px; min-width: 15px; padding: 0 3px; }
  .acc { position: relative; flex: none; display: grid; place-items: center; width: 38px; height: 38px; padding: 0; background: none; border: 0; border-radius: 50%; cursor: pointer; }
  .ring { position: absolute; inset: 0; width: 100%; height: 100%; rotate: -90deg; fill: none; stroke-width: 2.4; }
  .ring .t { stroke: var(--ink-4); } .ring .p { stroke: var(--ivory); stroke-linecap: round; transition: stroke-dashoffset .8s var(--ease); }
  .lv { position: absolute; left: 50%; bottom: -4px; translate: -50% 0; min-width: 17px; padding: 0 4px; font: 700 9.5px/13px var(--sans); text-align: center; color: var(--on-ivory); background: var(--ivory); border-radius: 7px; box-shadow: 0 0 0 2px var(--ink-1); }
  .live { position: absolute; right: 0; top: 0; width: 9px; height: 9px; border-radius: 50%; border: 2px solid var(--ink-1); background: var(--good); }
  .live.down { background: var(--bad); }

  /* téléphone : les pages en bas */
  .nav { position: fixed; z-index: 30; left: 0; right: 0; bottom: 0; display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); height: calc(var(--nav) + var(--sab)); padding-bottom: var(--sab); background: var(--ink-1); border-top: 1px solid var(--line-2); }
  .nav button { display: grid; justify-items: center; align-content: center; gap: 3px; min-width: 0; padding: 0; background: none; border: 0; color: var(--muted); font: 500 10px var(--sans); cursor: pointer; }
  .nav .tl { max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .nav .ts { display: none; }
  @media (max-width: 460px) { .nav .tl.long { display: none; } .nav .ts { display: block; } }
  .nav button.on { color: var(--text); }
  .nav button.on .ic { color: var(--ivory); }
  .nav .ic { position: relative; font-size: 21px; line-height: 0; }
  .nav .dot { position: absolute; top: -5px; right: -9px; min-width: 15px; height: 15px; padding: 0 4px; border-radius: 8px; font: 700 9.5px/15px var(--sans); font-style: normal; text-align: center; color: #fff; background: #e5484d; }
  .nav .dot.gold { color: #1d1506; background: var(--gold); }
  .nav .dot:empty { min-width: 8px; height: 8px; padding: 0; top: -2px; right: -5px; }
  @media (max-width: 420px) { .wallet small { display: none; } .brand { display: none; } }

  /* grand écran : les pages dans la barre du haut, et la page tient dans la fenêtre */
  @media (min-width: 1000px) {
    .shell { height: 100dvh; min-height: 560px; display: flex; flex-direction: column; padding: 0; }
    .top { position: static; flex: none; gap: 12px; }
    .brand b { display: block; }
    .nav { position: static; display: flex; gap: 2px; height: 100%; margin-left: 10px; padding: 0; background: none; border: 0; }
    .nav button { position: relative; display: flex; align-items: center; gap: 8px; padding: 0 12px; font-size: 14px; }
    .nav button:hover { color: var(--text); background: var(--ink-2); }
    .nav button::after { content: ""; position: absolute; left: 10px; right: 10px; bottom: -1px; height: 2px; background: transparent; }
    .nav button.on::after { background: var(--ivory); }
    .nav .ic { font-size: 18px; }
    .page { flex: 1; min-height: 0; overflow: auto; }
    .page > :global(*) { height: 100%; }
  }
  @media (min-width: 1000px) and (max-width: 1180px) { .nav .tl { display: none; } .brand b { display: none; } }
</style>
