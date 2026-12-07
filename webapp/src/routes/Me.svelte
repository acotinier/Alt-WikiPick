<script>
  // Toi sur une page : ta fiche (comme l'encadré d'un article), tes vitrines et tes cartes remarquables, le classement.
  import { call } from '../lib/api.js';
  import { color, compact, fmt, plural } from '../lib/format.js';
  import { go, route } from '../lib/router.svelte.js';
  import { app, coll, openCard, ui } from '../lib/store.svelte.js';
  import Albums from '../parts/Albums.svelte';
  import News from '../parts/News.svelte';
  import Style from '../parts/Style.svelte';
  import Ranking from '../parts/Ranking.svelte';
  import Avatar from '../ui/Avatar.svelte';
  import Card from '../ui/Card.svelte';
  import Icon from '../ui/Icon.svelte';
  import Sheet from '../ui/Sheet.svelte';

  let p = $state.raw(null), err = $state(''), news = $state(false), albums = $state(false), look = $state(false);
  call('profile_get', null).then((r) => { if (r.ok) p = r.profile; else if (!r.expired) err = r.error || 'Profil indisponible'; });
  $effect(() => { if (route.parts[1] === 'news') news = true; });
  const closeNews = () => { news = false; if (route.parts[1] === 'news') go('/me', true); };

  const s = $derived(coll.stats), rank = $derived(coll.rank || {});
  const maxU = $derived(s ? Math.max(1, ...s.rarities.map((r) => r.unique)) : 1);
  // doublons recyclables : exemplaires en trop × valeur de recyclage du site (hors verrouillées et chromatiques)
  const recycle = $derived.by(() => {
    const bank = app.info.bank || {};
    let n = 0, total = 0;
    for (const c of coll.cards) { if (c.locked || c.shiny || c.copies < 2 || bank[c.rarity] == null) continue; n += c.copies - 1; total += (c.copies - 1) * bank[c.rarity]; }
    return { n, total };
  });
  const full = (c) => coll.byCid.get(c.cid);
  const open = (c) => openCard(full(c) || c);
  const since = $derived(p && p.created ? new Date(p.created * 1000).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' }) : '');
</script>

<div class="board me">
  <section class="panel sheet-me">
    <div class="pb">
      <div class="id">
        <Avatar name={app.name || '?'} url={app.me?.avatar} size={64} />
        <div><h2 class="serif">{app.name}</h2><p class="muted fine">{since ? `Membre depuis le ${since}` : ''}</p></div>
      </div>
      {#if p?.bio}<p class="bio serif">{p.bio}</p>{/if}
      <div class="row acts">
        <button class="btn small albumsb" onclick={() => (albums = true)}>Mes albums</button>
        <button class="btn small lookb" onclick={() => (look = true)}>Apparence</button>
        <button class="btn small news" onclick={() => (news = true)}>Nouveautés</button>
        <button class="btn small account" onclick={() => (ui.menu = true)}>Compte et exports</button>
      </div>
      <dl class="facts">
        <div><dt>Classement</dt><dd>{rank.rank ? `#${fmt(rank.rank)} sur ${fmt(rank.total)}` : '—'}</dd></div>
        <div><dt>Points</dt><dd>{fmt(rank.points || 0)}</dd></div>
        {#if p?.guild}<div><dt>Guilde</dt><dd><button class="link" onclick={() => go('/social')}>[{p.guild.tag}] {p.guild.name}</button></dd></div>{/if}
        {#if p}<div><dt>Ami(e)s</dt><dd>{fmt(p.friends)}</dd></div><div><dt>Ventes</dt><dd>{fmt(p.stats.sales)}</dd></div>{/if}
        {#if s}
          <div><dt>Cartes uniques</dt><dd>{fmt(s.unique)}</dd></div>
          <div><dt>Exemplaires</dt><dd>{fmt(s.copies)}</dd></div>
          <div><dt>Cartes en doublon</dt><dd>{fmt(s.duplicates)}</dd></div>
          <div><dt>Chromatiques</dt><dd>{fmt(s.shiny)}</dd></div>
          <div><dt>Verrouillées</dt><dd>{fmt(s.locked)}</dd></div>
          {#if app.info.bank}<div title="Exemplaires en trop, hors verrouillées et chromatiques"><dt>Doublons recyclables</dt><dd>{fmt(recycle.total)} W ({fmt(recycle.n)} ex.)</dd></div>{/if}
        {/if}
      </dl>
      {#if s}
        <h3 class="sec">Raretés</h3>
        <div class="bars">
          {#each s.rarities as r}
            <div class="bar" style:--c={color(r.code)} title={`${plural(r.unique, 'carte')}, ${fmt(r.copies)} exemplaires`}>
              <span>{r.label}</span><div class="track"><i style:width="{(r.unique / maxU) * 100}%"></i></div><b class="num">{fmt(r.unique)}</b>
            </div>
          {/each}
        </div>
      {/if}
    </div>
  </section>

  <section class="panel shelves">
    <header class="ph"><h2>Vitrines et cartes remarquables</h2></header>
    <div class="pb">
      {#if err}<p class="muted">{err}</p>
      {:else if !p}<div class="skeleton" style="height:200px"></div>
      {:else if !p.showcases.length}<p class="muted">Tu n'as pas encore de vitrine : elles se créent sur wiki-pick.com, dans ton profil.</p>
      {:else}{#each p.showcases as v}
        <h3 class="sec">{v.name} <small class="muted num">{v.cards.length} / {p.slots}</small></h3>
        <div class="vgrid">{#each v.cards as c}<Card card={c} onclick={() => open(c)} />{/each}</div>
      {/each}{/if}
      {#if s?.top_reads.length}
        <h3 class="sec">Les plus lues</h3>
        <div class="vgrid">{#each s.top_reads as c (c.cid)}<Card card={full(c) || c} onclick={() => open(c)}><span class="tagl"><Icon name="eye" />{compact(c.reads)}</span></Card>{/each}</div>
      {/if}
      {#if s?.top_copies.length}
        <h3 class="sec">En plusieurs exemplaires</h3>
        <div class="vgrid">{#each s.top_copies as c (c.cid)}<Card card={full(c) || c} onclick={() => open(c)} />{/each}</div>
      {/if}
    </div>
  </section>

  <section class="panel rank"><Ranking /></section>
</div>

<Sheet open={news} onclose={closeNews} title="Nouveautés"><News /></Sheet>
<Sheet open={albums} onclose={() => (albums = false)} title="Mes albums" wide><Albums /></Sheet>
<Sheet open={look} onclose={() => (look = false)} title="Apparence du profil"><Style /></Sheet>

<style>
  .id { display: flex; gap: 12px; align-items: center; } .id h2 { font-size: 22px; overflow-wrap: anywhere; }
  .bio { margin-top: 8px; font-size: 15px; font-style: italic; white-space: pre-wrap; overflow-wrap: anywhere; }
  .acts { margin: 10px 0; }
  .facts { font-size: 13px; }
  .bars { display: grid; gap: 5px; }
  .bar { display: grid; grid-template-columns: 96px minmax(0, 1fr) auto; align-items: center; gap: 8px; font-size: 12.5px; }
  .track { height: 6px; background: var(--ink-3); border-radius: 3px; overflow: hidden; } .track i { display: block; height: 100%; background: var(--c); border-radius: 3px; }
  .vgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(128px, 1fr)); gap: 10px; }
  .tagl { position: absolute; left: 5px; top: 5px; z-index: 3; display: inline-flex; gap: 4px; align-items: center; padding: 0 7px; font: 600 11px/17px var(--sans); color: #fff; background: rgba(5, 7, 11, .75); border-radius: 99px; }
  @media (min-width: 1000px) { .me { grid-template-columns: 270px minmax(0, 1fr) 330px; } }
  @media (min-width: 1400px) { .me { grid-template-columns: 300px minmax(0, 1fr) 400px; } }
</style>
