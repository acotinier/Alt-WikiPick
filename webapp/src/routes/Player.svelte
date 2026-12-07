<script>
  // Le profil d'un joueur (#/player/<pseudo>) : sa fiche et ses actions, sa collection (réservée aux amis), ses vitrines.
  import { call } from '../lib/api.js';
  import { debounce, fmt, plural } from '../lib/format.js';
  import { go, route } from '../lib/router.svelte.js';
  import { openCard, openTrade, refreshMeSoon, run, toast } from '../lib/store.svelte.js';
  import Avatar from '../ui/Avatar.svelte';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Empty from '../ui/Empty.svelte';
  import FriendActions from '../ui/FriendActions.svelte';
  import Icon from '../ui/Icon.svelte';

  const name = $derived((route.parts[0] === 'player' && route.parts[1]) || null);
  let p = $state(null), err = $state(''), cards = $state.raw([]), page = $state(0), pages = $state(1), total = $state(0), q = $state(''), order = $state(''), loadingCards = $state(false), seq = 0, cseq = 0;

  async function load() {
    const n = name, mine = ++seq;
    p = null; err = ''; cards = []; total = 0;
    if (!n) return;
    const r = await call('profile_get', n);
    if (mine !== seq) return;
    if (!r.ok) { err = r.error || 'Profil introuvable'; return; }
    p = r.profile; page = 0; q = '';
    if (p.me || p.relation === 'friends') loadCards();
  }
  async function loadCards() {
    if (!p) return;
    const mine = ++cseq; loadingCards = true;
    const r = await call('player_cards', p.name, page, q, [], order);
    if (mine !== cseq) return;
    loadingCards = false;
    if (r.ok) { cards = r.cards; page = r.page; pages = r.pages; total = r.total; }
  }
  $effect(() => { name; load(); });
  const search = debounce(() => { page = 0; loadCards(); }, 280);
  const turn = (d) => { page += d; loadCards(); };

  const friendish = $derived(p && (p.me || p.relation === 'friends'));
  const since = $derived(p && p.created ? new Date(p.created * 1000).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' }) : '');
  const block = (on) => run(() => call('friend_action', on ? 'block' : 'unblock', p.name), () => { toast(on ? `${p.name} est bloqué(e).` : `${p.name} est débloqué(e).`, 'good'); refreshMeSoon(); load(); });
  const remove = () => run(() => call('friend_action', 'remove', p.name), () => { toast(`${p.name} ne fait plus partie de tes ami(e)s.`, 'good'); refreshMeSoon(); load(); });
</script>

{#if err}<Empty title="Profil introuvable" text={err} />
{:else if !p}<div class="skeleton" style="height:220px"></div>
{:else if p.blocked === 'moi'}
  <div><Empty title={`Tu as bloqué ${p.name}`} text="Vous ne vous voyez plus sur le site : ni ses messages, ni son profil." />
    <div class="row center"><button class="btn small" onclick={() => block(false)}>Débloquer</button></div></div>
{:else}
  <div class="board player">
    <section class="panel">
      <div class="pb">
        <div class="id"><Avatar name={p.name} url={p.avatar} size={64} />
          <div><h2 class="serif">{p.name}</h2><p class="muted fine">{since ? `Membre depuis le ${since}` : ''}</p>{#if p.relation === 'incoming'}<span class="pill">Veut être ton ami(e)</span>{/if}</div></div>
        {#if p.bio}<p class="bio serif">{p.bio}</p>{/if}
        {#if !p.me}
          <div class="row acts">
            {#if p.relation === 'friends'}<button class="btn primary small trade" onclick={() => openTrade(p.name)}><Icon name="swap" />Échanger</button>{:else}<FriendActions name={p.name} relation={p.relation} ondone={load} />{/if}
            <button class="btn small msg" onclick={() => go(`/social/${p.name}`)}><Icon name="chat" />Message</button>
            {#if p.relation === 'friends'}<ConfirmButton small variant="ghost" label="Retirer" confirm="Confirmer le retrait" onconfirm={remove} />{/if}
            <ConfirmButton small variant="ghost" label="Bloquer" confirm="Confirmer le blocage" onconfirm={() => block(true)} />
          </div>
        {/if}
        <dl class="facts">
          <div><dt>Classement</dt><dd>{p.rank ? `#${fmt(p.rank.rank)} sur ${fmt(p.rank.total)}` : '—'}</dd></div>
          <div><dt>Points</dt><dd>{fmt(p.rank ? p.rank.points : 0)}</dd></div>
          {#if p.guild}<div><dt>Guilde</dt><dd>[{p.guild.tag}] {p.guild.name}</dd></div>{/if}
          <div><dt>Cartes</dt><dd>{fmt(p.stats.cards)}</dd></div>
          <div><dt>Différentes</dt><dd>{fmt(p.stats.distinct)}</dd></div>
          <div><dt>Légendaires</dt><dd>{fmt(p.stats.legend)}</dd></div>
          <div><dt>Ventes</dt><dd>{fmt(p.stats.sales)}</dd></div>
          <div><dt>Ami(e)s</dt><dd>{fmt(p.friends)}</dd></div>
        </dl>
      </div>
    </section>

    <section class="panel theirs">
      <header class="ph">
        <h2>{p.me ? 'Ma collection' : 'Sa collection'}</h2>
        {#if friendish && total}<span class="count">{plural(total, 'carte différente', 'cartes différentes')}</span>{/if}
        <span class="sp"></span>
        {#if friendish}
          <label class="search"><Icon name="search" /><input type="search" placeholder="Chercher une carte" bind:value={q} oninput={search} /></label>
          <select class="order" aria-label="Ordre" bind:value={order} onchange={() => { page = 0; loadCards(); }}><option value="">Plus rares d'abord</option><option value="asc">Plus communes d'abord</option></select>
        {/if}
      </header>
      <div class="pb">
        {#if !friendish}<Empty title="Collection réservée aux ami(e)s" text={`Ajoute ${p.name} en ami(e) pour voir toute sa collection et lui proposer des échanges.`} />
        {:else}
          <div class="vgrid" class:dim={loadingCards}>
            {#each cards as x (x.card.cid + (x.card.shiny ? '*' : ''))}<Card card={{ ...x.card, copies: x.n }} onclick={() => openCard(x.card)} />{:else}{#if !loadingCards}<Empty title="Aucune carte" text={q ? 'Aucune carte ne correspond.' : "Rien n'a encore été collectionné."} />{/if}{/each}
          </div>
        {/if}
      </div>
      {#if friendish && pages > 1}<div class="pf pager"><button class="btn small" disabled={page <= 0} onclick={() => turn(-1)}>Précédent</button><span class="muted num">Page {page + 1} / {fmt(pages)}</span><button class="btn small" disabled={page >= pages - 1} onclick={() => turn(1)}>Suivant</button></div>{/if}
    </section>

    <section class="panel">
      <header class="ph"><h2>Vitrines</h2></header>
      <div class="pb">
        {#if p.private_showcases}<p class="muted">Ajoute {p.name} en ami(e) pour voir ses vitrines.</p>
        {:else if !p.showcases.length}<p class="muted">{p.name} n'expose encore aucune carte.</p>
        {:else}{#each p.showcases as v}
          <h3 class="sec">{v.name} <small class="muted num">{v.cards.length} / {p.slots}</small></h3>
          <div class="vgrid small">{#each v.cards as c}<Card card={c} width={150} onclick={() => openCard(c)} />{/each}</div>
        {/each}{/if}
      </div>
    </section>
  </div>
{/if}

<style>
  .id { display: flex; gap: 12px; align-items: center; } .id h2 { font-size: 22px; overflow-wrap: anywhere; }
  .bio { margin-top: 8px; font-size: 15px; font-style: italic; white-space: pre-wrap; overflow-wrap: anywhere; }
  .acts { margin: 10px 0; }
  .facts { font-size: 13px; margin-top: 8px; }
  .order { width: auto; } .search { max-width: 220px; }
  .vgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 10px; } .vgrid.dim { opacity: .45; }
  .vgrid.small { grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); }
  .pager { display: flex; align-items: center; justify-content: center; gap: 12px; }
  @media (min-width: 1000px) { .player { grid-template-columns: 270px minmax(0, 1fr) 300px; } }
</style>
