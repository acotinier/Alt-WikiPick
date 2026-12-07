<script>
  // Les échanges entre amis : ce qui attend (reçues puis envoyées) dans le panneau, le reste dans l'historique. Chaque action se confirme.
  import { call } from '../lib/api.js';
  import { ago, fmt, plural } from '../lib/format.js';
  import { app, collectionChanged, nowSrv, on, openCard, openTrade, refreshMeSoon, run, setSkew, toast } from '../lib/store.svelte.js';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Empty from '../ui/Empty.svelte';
  import Icon from '../ui/Icon.svelte';
  import Sheet from '../ui/Sheet.svelte';

  let { compact = false } = $props(); // téléphone : replié tant qu'on ne le demande pas
  const STATUS = { pending: 'En attente', accepted: 'Accepté', declined: 'Refusé', cancelled: 'Annulé', invalid: 'Annulé : cartes indisponibles', countered: 'Remplacé par une contre-proposition' };
  let trades = $state.raw([]), past = $state.raw(null), loading = $state(true), pick = $state(false), friends = $state([]), history = $state(false), asked = $state(null), seq = 0;
  const shown = $derived(!compact || (asked ?? !!app.me?.trades));

  async function load() {
    const mine = ++seq;
    const [inbox, sent] = await Promise.all([call('load_trades', 'received'), call('load_trades', 'sent')]);
    if (mine !== seq) return;
    loading = false;
    const bad = [inbox, sent].find((r) => !r.ok);
    if (bad) { if (!bad.expired) toast(bad.error || 'Échanges indisponibles', 'error'); return; }
    setSkew(inbox.now); trades = [...inbox.trades, ...sent.trades].filter((t) => t.status === 'pending');
  }
  load();
  $effect(() => on('trade', () => load()));
  $effect(() => { const h = () => load(); addEventListener('altwp:trades-changed', h); return () => removeEventListener('altwp:trades-changed', h); });

  async function showHistory() {
    history = true; past = null;
    const r = await call('load_trades', 'history');
    if (r.ok) past = r.trades; else { history = false; if (!r.expired) toast(r.error || 'Historique indisponible', 'error'); }
  }
  const after = (msg) => () => { toast(msg, 'good'); collectionChanged(); refreshMeSoon(); load(); };
  const accept = (t) => run(() => call('trade_action', 'accept', t.id), after('Échange conclu : les cartes ont changé de main.'));
  const decline = (t) => run(() => call('trade_action', 'decline', t.id), after('Proposition refusée.'));
  const cancel = (t) => run(() => call('trade_action', 'cancel', t.id), after('Proposition annulée.'));
  const summary = (t) => `Proposition de ${t.other} : tu donnes ${plural(t.give.length, 'carte')}${t.give_coins ? ` et ${fmt(t.give_coins)} Wikiki` : ''}, tu reçois ${plural(t.get.length, 'carte')}${t.get_coins ? ` et ${fmt(t.get_coins)} Wikiki` : ''}.`;
  async function newTrade() { const r = await call('friends_get'); if (r.ok) { friends = r.friends; pick = true; } else toast(r.error || "Liste d'amis indisponible", 'error'); }
</script>

{#snippet trade(t)}
  <article class="trade">
    <header><div><b class="serif">{t.incoming ? `${t.other} te propose un échange` : `Ta proposition à ${t.other}`}</b><small class="muted">{ago(t.created, nowSrv())}{t.closed ? `, terminé ${ago(t.closed, nowSrv())}` : ''}</small></div>
      {#if t.status !== 'pending' && STATUS[t.status]}<span class="pill st {t.status}">{STATUS[t.status]}</span>{/if}</header>
    {#if t.message}<p class="msg serif">« {t.message} »</p>{/if}
    {#if !t.valid && t.status === 'pending'}<p class="warn">Une des cartes n'est plus disponible : cet échange ne peut plus être conclu.</p>{/if}
    <div class="cols">
      {#each [['Tu donnes', t.give, t.give_coins], ['Tu reçois', t.get, t.get_coins]] as [title, cards, coins], k}
        {#if k}<span class="swap"><Icon name="swap" /></span>{/if}
        <div class="col"><h3 class="eyebrow">{title}</h3>
          <div class="cards">{#each cards as c}<div class="c"><Card card={c} mini onclick={() => openCard(c)} /></div>{:else}{#if !coins}<small class="muted">Rien</small>{/if}{/each}</div>
          {#if coins}<span class="price serif"><Icon name="coin" />{fmt(coins)}</span>{/if}</div>
      {/each}
    </div>
    {#if t.status === 'pending'}
      <div class="row">
        {#if t.incoming}
          <ConfirmButton variant="primary" small label="Accepter l'échange" confirm="Confirmer l'échange" disabled={!t.valid} onconfirm={() => accept(t)} />
          <button class="btn small" onclick={() => openTrade(t.other, t.id, summary(t))}>Contre-proposer</button>
          <ConfirmButton variant="danger" small label="Refuser" confirm="Confirmer le refus" onconfirm={() => decline(t)} />
        {:else}<ConfirmButton variant="danger" small label="Annuler ma proposition" confirm="Confirmer l'annulation" onconfirm={() => cancel(t)} />{/if}
      </div>
    {/if}
  </article>
{/snippet}

<header class="ph">
  <h2>Échanges</h2>
  {#if trades.length}<span class="count">{plural(trades.length, 'en attente', 'en attente')}</span>{/if}
  <span class="sp"></span>
  <button class="btn small ghost hist" onclick={showHistory}>Historique</button>
  <button class="btn small newt" onclick={newTrade}><Icon name="plus" />Proposer</button>
  {#if compact}<button class="btn small unfold" aria-expanded={shown} onclick={() => (asked = !shown)}>{shown ? 'Replier' : 'Voir'}</button>{/if}
</header>
{#if shown}
  <div class="pb">
    {#if loading}<div class="skeleton" style="height:120px"></div>
    {:else}<div class="list">{#each trades as t (t.id)}{@render trade(t)}{:else}<p class="muted">Aucun échange en attente. Les échanges se font entre amis.</p>{/each}</div>{/if}
  </div>
{/if}

<Sheet open={history} onclose={() => (history = false)} title="Échanges terminés">
  {#if !past}<div class="skeleton" style="height:160px"></div>
  {:else if !past.length}<Empty title="Aucun échange terminé" />
  {:else}<div class="list">{#each past as t (t.id)}{@render trade(t)}{/each}</div>{/if}
</Sheet>

<Sheet open={pick} onclose={() => (pick = false)} title="Échanger avec qui ?">
  {#if !friends.length}<Empty title="Pas encore d'amis" text="Les échanges se font entre amis : ajoute-en depuis la page Social." />
  {:else}<div class="list">{#each friends as f}<button class="item fr" onclick={() => { pick = false; openTrade(f.name); }}><b class="serif">{f.name}</b>{#if f.fav}<small class="muted">favori</small>{/if}</button>{/each}</div>{/if}
</Sheet>

<style>
  .trade { display: grid; gap: 8px; padding: 10px; background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); }
  header:not(.ph) { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
  .trade header b { font-size: 15px; display: block; } .trade header small { font-size: 12px; }
  .st.accepted { color: var(--good); border-color: color-mix(in srgb, var(--good) 45%, transparent); }
  .st.declined, .st.cancelled, .st.invalid { color: #ff9c9c; border-color: color-mix(in srgb, var(--bad) 40%, transparent); }
  .msg { font-size: 15px; font-style: italic; }
  .warn { padding: 6px 10px; font-size: 12.5px; background: color-mix(in srgb, var(--warn) 9%, transparent); border: 1px solid color-mix(in srgb, var(--warn) 35%, transparent); border-radius: var(--rad-s); }
  .cols { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: flex-start; }
  .col h3 { margin-bottom: 5px; } .cards { display: flex; flex-wrap: wrap; gap: 5px; } .c { width: 42px; }
  .swap { align-self: center; color: var(--muted); }
  .price { display: inline-flex; align-items: center; gap: 5px; margin-top: 5px; font-size: 15px; font-weight: 600; } .price :global(.i) { color: var(--gold); font-size: 13px; }
  .fr { width: 100%; justify-content: space-between; cursor: pointer; font: inherit; color: inherit; text-align: left; } .fr b { font-size: 17px; }
</style>
