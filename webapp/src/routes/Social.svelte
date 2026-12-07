<script>
  // Tout le social sur une page : les joueurs à gauche (amis et conversations en une seule liste), la discussion au centre (celle du
  // joueur choisi, sinon le tchat de ta guilde), ta guilde et l'arène à droite. Adresse : #/social/<pseudo>.
  // Les messages des autres sont toujours du texte, jamais du HTML.
  import { MediaQuery } from 'svelte/reactivity';
  import { call } from '../lib/api.js';
  import { ago, debounce, same } from '../lib/format.js';
  import { gd, guildAct, loadGuild, seenGuildChat } from '../lib/guild.svelte.js';
  import { go, route } from '../lib/router.svelte.js';
  import { app, nowSrv, on, openTrade, refreshMeSoon, run, toast } from '../lib/store.svelte.js';
  import Arena from '../parts/Arena.svelte';
  import Guild from '../parts/Guild.svelte';
  import Avatar from '../ui/Avatar.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import FriendActions from '../ui/FriendActions.svelte';
  import Icon from '../ui/Icon.svelte';
  import SendBox from '../ui/SendBox.svelte';

  const wide = new MediaQuery('min-width: 1000px');
  const current = $derived((route.parts[0] === 'social' && route.parts[1]) || null);
  let convs = $state.raw([]), friends = $state.raw(null), arena = $state.raw(null), arenaErr = $state('');
  let thread = $state(null), q = $state(''), found = $state([]), draft = $state(''), gdraft = $state(''), sending = $state(false), body = $state(null), chat = $state(null), seq = 0;

  async function loadPeople() {
    const [c, f] = await Promise.all([call('conversations_get'), call('friends_list')]);
    if (c.ok) convs = c.conversations;
    if (f.ok) friends = f; else if (!f.expired) toast(f.error || 'Amis indisponibles', 'error');
  }
  loadPeople();
  loadGuild();
  call('combat_info').then((r) => { if (r.ok) arena = r; else arenaErr = r.error || 'Arène indisponible'; });

  // une seule liste : amis et conversations, ce qui attend une réponse d'abord
  const people = $derived.by(() => {
    const online = new Set((arena?.opponents || []).filter((o) => o.online).map((o) => o.name));
    const m = new Map((friends?.friends || []).map((u) => [u.name, { ...u, friend: true, unread: 0, created: 0 }]));
    for (const c of convs) m.set(c.name, { ...c, ...m.get(c.name), last: c.last, mine: c.mine, unread: c.unread, created: c.created, blocked: c.blocked });
    return [...m.values()].map((u) => ({ ...u, online: online.has(u.name) }))
      .sort((a, b) => (b.unread > 0) - (a.unread > 0) || b.created - a.created || (b.fav || false) - (a.fav || false) || a.name.localeCompare(b.name, 'fr'));
  });
  const me = $derived(people.find((u) => same(u.name, current)));

  const bottom = (el) => queueMicrotask(() => { if (el) el.scrollTop = el.scrollHeight; });
  async function loadThread() {
    const name = current, mine = ++seq;
    if (!name) { thread = null; return; }
    const r = await call('thread_get', name);
    if (mine !== seq) return;
    if (!r.ok) { if (!r.expired) toast(r.error || 'Conversation indisponible', 'error'); return; }
    thread = r.thread;
    bottom(body);
    refreshMeSoon();
    call('conversations_get').then((c) => { if (c.ok) convs = c.conversations; });
  }
  $effect(() => { current; thread = null; draft = ''; loadThread(); });
  $effect(() => on('message', (d) => { if (same(d.from, current)) loadThread(); else loadPeople(); }));
  let t;
  $effect(() => on('guild', () => { clearTimeout(t); t = setTimeout(loadGuild, 600); }));
  $effect(() => { if (!current && gd.g?.chat.length && chat) { bottom(chat); seenGuildChat(); } });

  const search = debounce(async (v) => {
    if (!v.trim()) { found = []; return; }
    const r = await call('players_search', v.trim());
    found = r.ok ? r.users.filter((u) => !u.me) : [];
  }, 280);
  const openWith = (n) => { q = ''; found = []; go(`/social/${n}`); };
  const again = () => { loadPeople(); search(q); };
  const send = async (text, clear) => {
    sending = true;
    const r = await run(() => call('message_send', current, text), () => {});
    sending = false;
    if (r) { clear(); loadThread(); }
  };
  async function sendGuild(text, clear) { sending = true; const r = await guildAct('chat', null, text); sending = false; if (r) clear(); }
  const star = () => run(() => call('friend_favorite', me.name, !me.fav), loadPeople);
  const remove = () => run(() => call('friend_action', 'remove', thread.with), () => { toast(`${thread.with} ne fait plus partie de tes ami(e)s.`, 'good'); refreshMeSoon(); loadPeople(); loadThread(); });
  const block = (on_) => run(() => call('friend_action', on_ ? 'block' : 'unblock', current), () => { toast(on_ ? `${current} est bloqué(e) : vous ne vous verrez plus sur le site.` : `${current} est débloqué(e).`, 'good'); loadPeople(); if (on_) go('/social'); else loadThread(); });
</script>

<div class="board social" class:in-thread={!!current}>
  <section class="panel people">
    <header class="ph"><label class="search"><Icon name="search" /><input type="search" placeholder="Chercher un joueur" autocomplete="off" bind:value={q} oninput={() => search(q)} /></label></header>
    <div class="pb">
      {#if q.trim()}
        <div class="list found">{#each found as u}
          <div class="item"><Avatar name={u.name} url={u.avatar} size={32} /><button class="link nm serif" onclick={() => go(`/player/${u.name}`)}>{u.name}</button><span class="sp"></span>
            <button class="icon-btn write" aria-label={`Écrire à ${u.name}`} onclick={() => openWith(u.name)}><Icon name="chat" /></button>
            <FriendActions name={u.name} relation={u.relation} ondone={again} /></div>
        {:else}<p class="muted">Aucun joueur ne correspond.</p>{/each}</div>
      {:else}
        {#if friends?.incoming.length}
          <h3 class="sec">Demandes reçues</h3>
          <div class="list incoming">{#each friends.incoming as u}<div class="item"><Avatar name={u.name} url={u.avatar} size={32} /><button class="link nm serif" onclick={() => go(`/player/${u.name}`)}>{u.name}</button><span class="sp"></span><FriendActions name={u.name} relation="incoming" ondone={loadPeople} /></div>{/each}</div>
        {/if}
        <div class="convs">
          {#if gd.g}
            <button class="conv guildc" class:on={!current} onclick={() => go('/social')}><span class="gdot" style:background={gd.g.color}></span><span class="tx"><b class="serif">Tchat de guilde</b><small class="muted">{gd.g.name}</small></span></button>
          {/if}
          {#if !friends}<div class="skeleton" style="height:150px"></div>
          {:else}
            {#each people as u (u.name)}
              <button class="conv" class:on={same(u.name, current)} class:unread={u.unread} onclick={() => openWith(u.name)}>
                <span class="who"><Avatar name={u.name} url={u.avatar} size={34} />{#if u.online}<i class="on-dot" title="En ligne"></i>{/if}</span>
                <span class="tx"><b class="serif">{#if u.fav}<i class="fav">★</i>{/if}{u.name}{#if u.blocked}<em>Bloqué</em>{/if}</b><small class="muted">{u.last ? (u.mine ? 'Toi : ' : '') + u.last : u.friend ? 'Ami(e)' : 'Joueur'}</small></span>
                {#if u.unread}<i class="badge">{u.unread}</i>{:else if u.created}<small class="when muted">{ago(u.created, nowSrv())}</small>{/if}
              </button>
            {:else}<p class="muted">Pas encore d'ami(e)s : cherche des joueurs ci-dessus. Les échanges se font entre amis.</p>{/each}
          {/if}
        </div>
        {#if friends?.outgoing.length}
          <h3 class="sec">Demandes envoyées</h3>
          <div class="list">{#each friends.outgoing as u}<div class="item"><Avatar name={u.name} url={u.avatar} size={32} /><button class="link nm serif" onclick={() => go(`/player/${u.name}`)}>{u.name}</button><span class="sp"></span><FriendActions name={u.name} relation="outgoing" ondone={loadPeople} /></div>{/each}</div>
        {/if}
      {/if}
    </div>
  </section>

  <section class="panel talk">
    {#if current}
      <header class="ph thead">
        {#if !wide.current}<button class="icon-btn back" aria-label="Retour" onclick={() => go('/social')}><Icon name="back" /></button>{/if}
        <Avatar name={current} url={thread?.avatar} size={30} />
        <button class="link name serif" onclick={() => go(`/player/${current}`)}>{current}</button>
        {#if thread?.friend}<span class="pill good">Ami(e)</span>{/if}
        <span class="sp"></span>
        {#if thread}
          {#if thread.friend}
            <button class="icon-btn star" class:on={me?.fav} aria-label={me?.fav ? 'Retirer des favoris' : 'Mettre en favori'} aria-pressed={!!me?.fav} onclick={star}><Icon name="star" /></button>
            <button class="btn small trade" onclick={() => openTrade(thread.with)}><Icon name="swap" />Échanger</button>
            <ConfirmButton small variant="ghost" label="Retirer" confirm="Confirmer le retrait" onconfirm={remove} />
          {/if}
          {#if thread.blocked === 'moi'}<button class="btn small" onclick={() => block(false)}>Débloquer</button>
          {:else if thread.blocked !== 'lui'}<ConfirmButton small variant="ghost" label="Bloquer" confirm="Confirmer le blocage" onconfirm={() => block(true)} />{/if}
        {/if}
      </header>
      <div class="pb bubbles" bind:this={body}>
        {#if !thread}<div class="skeleton" style="height:200px"></div>
        {:else}{#each thread.messages as m (m.id)}<div class="bub" class:mine={m.mine}>{m.text}</div>
          {:else}<p class="muted first">Écris ton premier message à {thread.with}.</p>{/each}{/if}
      </div>
      {#if thread}
        <div class="pf">
          {#if thread.blocked === 'moi'}<p class="muted">Tu as bloqué {thread.with} : vous ne pouvez plus vous écrire.</p>
          {:else if thread.blocked === 'lui'}<p class="muted">Tu ne peux plus écrire à {thread.with}.</p>
          {:else}<SendBox placeholder={`Écrire à ${thread.with}…`} max={1000} busy={sending} bind:value={draft} onsend={send} />{/if}
        </div>
      {/if}
    {:else}
      <header class="ph"><h2>{gd.g ? 'Tchat de guilde' : 'Discussion'}</h2></header>
      <div class="pb bubbles gchat" bind:this={chat}>
        {#if gd.g}
          {#each gd.g.chat as m (m.id)}{@const mine = app.me && m.uid === app.me.id}<div class="bub" class:mine>{#if !mine}<b>{m.name}</b>{/if}<span>{m.text}</span><small>{ago(m.ts, nowSrv())}</small></div>
          {:else}<p class="muted first">Personne n'a encore parlé ici. Lance la discussion.</p>{/each}
        {:else}<p class="muted first">Choisis un joueur dans la liste pour lui écrire.</p>{/if}
      </div>
      {#if gd.g}<div class="pf"><SendBox placeholder="Écris à ta guilde…" max={400} busy={sending} bind:value={gdraft} onsend={sendGuild} /></div>{/if}
    {/if}
  </section>

  <div class="aside">
    <section class="panel guild"><Guild /></section>
    <section class="panel arena"><Arena info={arena} err={arenaErr} /></section>
  </div>
</div>

<style>
  .people .ph .search { flex: 1; }
  .nm { color: var(--text); font-weight: 600; font-size: 15px; overflow-wrap: anywhere; min-width: 0; }
  .item { flex-wrap: wrap; }
  .convs { display: grid; gap: 1px; align-content: start; }
  .conv { display: flex; align-items: center; gap: 10px; width: 100%; padding: 6px 8px; text-align: left; cursor: pointer; background: none; border: 0; border-radius: var(--rad-m); color: inherit; }
  .conv:hover { background: var(--ink-2); } .conv.on { background: var(--ink-3); }
  .who { position: relative; flex: none; display: grid; }
  .on-dot { position: absolute; right: -1px; bottom: -1px; width: 10px; height: 10px; border-radius: 50%; border: 2px solid var(--ink-1); background: var(--good); }
  .gdot { flex: none; width: 34px; height: 34px; border-radius: var(--rad-m); }
  .tx { display: grid; flex: 1; min-width: 0; } .tx b { font-size: 15px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .tx small { font-size: 12.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .conv.unread small { color: var(--text); font-weight: 500; } .fav { color: var(--gold); font-style: normal; margin-right: 4px; }
  em { margin-left: 6px; font: 600 11px var(--sans); font-style: normal; color: #ff9c9c; } .when { font-size: 11px; flex: none; }
  .name { color: var(--text); font-size: 17px; font-weight: 600; overflow-wrap: anywhere; min-width: 0; }
  .star.on { color: var(--gold); } .star.on :global(.i) { fill: currentColor; }
  .talk .pb.bubbles { display: flex; flex-direction: column; gap: 6px; }
  .bub { align-self: flex-start; max-width: 82%; padding: 7px 12px; white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.4; background: var(--ink-3); border-radius: 12px 12px 12px 3px; }
  .bub b { display: block; font: 600 12px var(--sans); color: var(--gold); } .bub small { display: block; font-size: 11px; opacity: .6; }
  .bub span { display: block; }
  .bub.mine { align-self: flex-end; color: var(--on-ivory); background: var(--ivory); border-radius: 12px 12px 3px 12px; }
  .first { margin: auto; text-align: center; }
  .aside { display: grid; gap: var(--gap); min-width: 0; }

  @media (max-width: 999px) {
    .talk .pb.bubbles { min-height: 220px; max-height: 56dvh; overflow-y: auto; }
    .social.in-thread .people, .social.in-thread .aside { display: none; }
    /* la discussion tient entre la barre du haut et celle du bas : le champ d'envoi reste visible */
    .social.in-thread .talk { height: calc(100dvh - var(--top) - var(--nav) - var(--sat) - var(--sab) - 2 * var(--gut)); }
    .social.in-thread .talk .pb.bubbles { max-height: none; }
  }
  @media (min-width: 1000px) {
    .social { grid-template-columns: 260px minmax(0, 1fr) 330px; }
    .aside { grid-template-rows: minmax(0, 3fr) minmax(0, 2fr); min-height: 0; }
  }
  @media (min-width: 1400px) { .social { grid-template-columns: 300px minmax(0, 1fr) 400px; } }
</style>
