<script>
  // Ta guilde : son rang et le fil (ce que les membres ont sorti de plus beau). Membres, demandes et classement s'ouvrent par-dessus.
  // Le tchat est au centre de la page. Le fil ne se lit que de l'intérieur ; les actions de gestion se confirment.
  import { call } from '../lib/api.js';
  import { ago, color, fmt, plural } from '../lib/format.js';
  import { gd, guildAct, loadGuild } from '../lib/guild.svelte.js';
  import { go } from '../lib/router.svelte.js';
  import { app, nowSrv, openCard, run, toast } from '../lib/store.svelte.js';
  import Avatar from '../ui/Avatar.svelte';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Empty from '../ui/Empty.svelte';
  import Icon from '../ui/Icon.svelte';
  import SendBox from '../ui/SendBox.svelte';
  import Sheet from '../ui/Sheet.svelte';

  let sheet = $state(null), other = $state(null), open = $state([]), cdraft = $state({}), form = $state({ name: '', tag: '', descr: '' });
  const g = $derived(gd.g), list = $derived(gd.list);
  const shown = $derived(other || g);

  const tint = (x) => (x && x.color ? `--g:${x.color}` : '');
  const what = (f) => (f.card.shiny ? 'une carte chromatique' : `une ${(app.names[f.card.rarity] || f.card.rarity).toLowerCase()}`);
  const toggleOpen = (id) => (open = open.includes(id) ? open.filter((x) => x !== id) : [...open, id]);
  async function sendComment(f, text, clear) { const r = await guildAct('comment', f.id, text); if (r) clear(); }
  const like = (f) => run(() => call('guild_action', 'like', f.id), (r) => { f.liked = r.liked; f.likes = Math.max(0, f.likes + (r.liked ? 1 : -1)); });
  async function visit(id) {
    if (g && id === g.id) { other = null; sheet = 'members'; return; }
    const r = await call('guild_get', id);
    if (r.ok) { other = r.guild; sheet = 'members'; } else toast(r.error || 'Guilde indisponible', 'error');
  }
  const close = () => { sheet = null; other = null; };
  const person = (n) => { close(); go(`/player/${n}`); };
  const apply = (x) => guildAct('apply', x.id, null, 'Demande envoyée au chef de la guilde.', () => { loadGuild(); if (other) visit(x.id); });
  const unapply = (x) => guildAct('apply/cancel', x.id, null, 'Demande annulée.', () => { loadGuild(); if (other) visit(x.id); });
  const found = () => guildAct('create', form, null, 'Ta guilde est fondée !', () => { close(); loadGuild(); });
  const leave = () => run(() => call('guild_action', 'leave'), (r) => { toast(r.dissolved ? 'Tu étais le dernier membre : la guilde est dissoute.' : 'Tu as quitté la guilde.', 'good'); close(); loadGuild(); });
</script>

{#snippet guildRow(x)}
  <div class="item" class:me={list && x.id === list.mine}>
    <span class="gtag sm" style={tint(x)}>{x.tag}</span>
    <div class="tx"><button class="link nm serif" onclick={() => visit(x.id)}>{x.name}</button><small class="muted">#{x.rank}, {plural(x.members, 'membre')}, {fmt(x.score)} pts{x.descr ? ' : ' + x.descr : ''}</small></div>
    {#if list && !list.mine}{#if x.applied}<ConfirmButton small variant="ghost" label="Demandée" confirm="Annuler" onconfirm={() => unapply(x)} />
      {:else}<ConfirmButton small variant="primary" label="Rejoindre" onconfirm={() => apply(x)} />{/if}{/if}
  </div>
{/snippet}

<header class="ph">
  {#if g}
    <span class="gtag sm" style={tint(g)}>{g.tag}</span>
    <h2>{g.name}</h2>
    <span class="sp"></span>
    <button class="btn small members" onclick={() => (sheet = 'members')}>Membres {g.members.length}</button>
    {#if g.is_manager && g.applications.length}<button class="btn small primary applies" onclick={() => (sheet = 'apply')}>Demandes {g.applications.length}</button>{/if}
    <button class="btn small ghost board-b" onclick={() => (sheet = 'board')}>Guildes</button>
  {:else}
    <h2>Guildes</h2>
    <span class="sp"></span>
    {#if list && !list.mine}<button class="btn small primary create" onclick={() => (sheet = 'create')}><Icon name="plus" />Fonder</button>{/if}
  {/if}
</header>

<div class="pb">
  {#if gd.err}<Empty title="Guildes indisponibles" text={gd.err} />
  {:else if !list}<div class="skeleton" style="height:140px"></div>
  {:else if !g}
    <p class="muted intro">Une guilde vaut ce que valent les collections de ses membres. Le fil et le tchat ne se lisent que de l'intérieur.</p>
    <div class="list">{#each list.guilds as x}{@render guildRow(x)}{:else}<p class="muted">Aucune guilde pour l'instant : sois le premier à en fonder une.</p>{/each}</div>
  {:else}
    <p class="muted rank">#{g.rank || '—'} sur {plural(g.count, 'guilde')}, {fmt(g.score)} points, {g.members.length} / {g.max_members} membres, chef : {g.leader || '—'}.{g.descr ? ' ' + g.descr : ''}</p>
    <div class="list">
      {#each g.feed as f (f.id)}
        <article class="gf">
          <div class="fc"><Card card={f.card} width={150} onclick={() => openCard(f.card)} /></div>
          <div class="fb">
            <p class="ft"><button class="link nm serif" onclick={() => person(f.name)}>{f.name}</button> a sorti <b style:color={color(f.card.rarity)}>{what(f)}</b></p>
            <p class="muted fs">« {f.card.name} », {ago(f.ts, nowSrv())}</p>
            <div class="fa"><button class="pact like" class:on={f.liked} aria-label="J'aime" aria-pressed={f.liked} onclick={() => like(f)}><Icon name="heart" />{f.likes}</button>
              <button class="pact coms" class:on={open.includes(f.id)} aria-label="Commentaires" aria-expanded={open.includes(f.id)} onclick={() => toggleOpen(f.id)}><Icon name="chat" />{f.comments.length}</button><span class="sp"></span><span class="pts num">+{fmt(f.points)} pts</span></div>
            {#if open.includes(f.id)}
              <div class="gcom">{#each f.comments as c}<div class="cm"><button class="link nm serif" onclick={() => person(c.name)}>{c.name}</button> {c.text}<small class="muted">, {ago(c.ts, nowSrv())}</small>
                {#if c.can_delete}<ConfirmButton small variant="ghost" label="Supprimer" confirm="Confirmer" onconfirm={() => guildAct('comment/delete', c.id)} />{/if}</div>{/each}
                <SendBox placeholder="Féliciter, commenter…" max={400} bind:value={cdraft[f.id]} onsend={(t, clear) => sendComment(f, t, clear)} /></div>
            {/if}
          </div>
        </article>
      {:else}<p class="muted">Rien d'exceptionnel pour l'instant : dès qu'un membre tire une légendaire, une mythique ou une chromatique, elle s'affiche ici.</p>{/each}
    </div>
  {/if}
</div>

<Sheet open={sheet === 'members' && !!shown} onclose={close} title={shown ? `[${shown.tag}] ${shown.name}` : ''}>
  {#if shown}
    <p class="muted rank">{shown.descr || 'Pas de description.'} {plural(shown.members.length, 'membre')}, {fmt(shown.score)} points.</p>
    <div class="list">
      {#each shown.members as m, i}
        <div class="item" class:me={m.me}>
          <span class="rk num">{i + 1}</span><Avatar name={m.name} size={32} />
          <div class="tx"><span><button class="link nm serif" onclick={() => person(m.name)}>{m.name}</button>{#if m.leader} <span class="pill gold">Chef</span>{:else if m.officer} <span class="pill">Officier</span>{/if}</span>
            <small class="muted">{fmt(m.total)} pts{m.joined ? `, membre ${ago(m.joined, nowSrv())}` : ''}</small></div>
          {#if shown.is_leader && !m.me}<ConfirmButton small variant="ghost" label={m.officer ? 'Retirer officier' : 'Officier'} confirm="Confirmer" onconfirm={() => guildAct('officier', m.name, !m.officer)} />{/if}
          {#if shown.is_manager && !m.me && !m.leader && (shown.is_leader || !m.officer)}<ConfirmButton small variant="ghost" label="Exclure" confirm="Confirmer l'exclusion" onconfirm={() => guildAct('kick', m.name)} />{/if}
        </div>
      {/each}
    </div>
    <div class="row below">
      {#if shown.is_member}<ConfirmButton small variant="ghost" label="Quitter la guilde" confirm="Confirmer : quitter" onconfirm={leave} />
      {:else if list && !list.mine}{#if shown.applied}<ConfirmButton small variant="ghost" label="Demandée, annuler" confirm="Confirmer" onconfirm={() => unapply(shown)} />{:else}<ConfirmButton small variant="primary" label="Demander à rejoindre" onconfirm={() => apply(shown)} />{/if}{/if}
    </div>
  {/if}
</Sheet>

<Sheet open={sheet === 'apply' && !!g} onclose={close} title="Demandes pour rejoindre">
  <div class="list">{#each g?.applications || [] as a}<div class="item"><Avatar name={a.name} size={32} /><div class="tx"><button class="link nm serif" onclick={() => person(a.name)}>{a.name}</button><small class="muted">a demandé {ago(a.created, nowSrv())}</small></div>
      <ConfirmButton small variant="primary" label="Accepter" onconfirm={() => guildAct('apply/accept', a.name, null, `${a.name} rejoint la guilde !`)} /><ConfirmButton small variant="ghost" label="Refuser" confirm="Confirmer" onconfirm={() => guildAct('apply/decline', a.name, null, 'Demande refusée.')} /></div>
    {:else}<p class="muted">Aucune demande en attente.</p>{/each}</div>
</Sheet>

<Sheet open={sheet === 'board'} onclose={close} title="Classement des guildes">
  <div class="list">{#each list?.guilds || [] as x}{@render guildRow(x)}{/each}</div>
</Sheet>

<Sheet open={sheet === 'create'} onclose={close} title="Fonder une guilde">
  <div class="form"><label>Nom<input class="field" maxlength="30" placeholder="Les Encyclopédistes" bind:value={form.name} /></label>
    <label>Blason (2 à 5 lettres)<input class="field" maxlength="5" placeholder="WIKI" bind:value={form.tag} /></label>
    <label>Description<textarea class="field" rows="3" maxlength="200" placeholder="Ce qui rassemble ta guilde" bind:value={form.descr}></textarea></label>
    <ConfirmButton variant="primary" block label="Fonder la guilde" confirm={() => `Confirmer : fonder « ${form.name.trim()} »`} check={() => (form.name.trim().length < 2 || !/^[a-z0-9]{2,5}$/i.test(form.tag.trim()) ? 'Donne un nom (2 caractères au moins) et un blason de 2 à 5 lettres ou chiffres.' : '')} onconfirm={found} /></div>
</Sheet>

<style>
  .gtag { flex: none; display: inline-grid; place-items: center; min-width: 44px; height: 28px; padding: 0 8px; border-radius: var(--rad-s); font: 700 12px var(--sans); letter-spacing: .05em; color: #fff; text-shadow: 0 1px 4px rgba(0, 0, 0, .5); background: var(--g, #8b5cf6); }
  .intro, .rank { font-size: 13px; margin-bottom: 8px; }
  .tx { display: grid; flex: 1; min-width: 0; } .tx small { font-size: 12px; }
  .nm { color: var(--text); font-weight: 600; font-size: 15px; overflow-wrap: anywhere; }
  .item { flex-wrap: wrap; } .item.me { border-color: var(--ivory); }
  .rk { width: 20px; color: var(--muted); text-align: center; }
  .below { margin-top: 12px; }
  .gf { display: flex; gap: 10px; padding: 8px; background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); }
  .fc { flex: none; width: 74px; } .fb { flex: 1; min-width: 0; display: grid; gap: 3px; align-content: start; }
  .ft { font: 500 14.5px/1.3 var(--serif); } .fs { font-size: 12px; } .fa { display: flex; align-items: center; gap: 6px; } .pts { color: var(--gold); font-weight: 600; font-size: 13px; }
  .pact { display: inline-flex; align-items: center; gap: 5px; min-height: 28px; padding: 0 9px; color: var(--muted); font: 500 12.5px var(--sans); cursor: pointer; background: var(--ink-1); border: 1px solid var(--line); border-radius: 99px; }
  .pact.on { color: #ff8da6; border-color: rgba(255, 110, 150, .4); } .like.on :global(.i) { fill: currentColor; }
  .gcom { display: grid; gap: 6px; margin-top: 4px; padding-top: 8px; border-top: 1px solid var(--line); } .cm { font-size: 13px; overflow-wrap: anywhere; } .cm .nm { font-size: 13px; }
  .form { display: grid; gap: 12px; } .form label { display: grid; gap: 5px; font-size: 13px; color: var(--muted); }
</style>
