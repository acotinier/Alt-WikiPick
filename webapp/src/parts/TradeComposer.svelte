<script>
  // Composer un échange (ou une contre-proposition) : les deux côtés à la fois, jusqu'à 10 cartes de chacun, plus des Wikiki. Envoyer demande une confirmation.
  import { call } from '../lib/api.js';
  import { fmt, plural, rarityRank } from '../lib/format.js';
  import { coll, collectionChanged, refreshMeSoon, run, toast, ui } from '../lib/store.svelte.js';
  import { go } from '../lib/router.svelte.js';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Empty from '../ui/Empty.svelte';
  import Icon from '../ui/Icon.svelte';
  import Sheet from '../ui/Sheet.svelte';

  const t = $derived(ui.trade);
  let q = $state({ give: '', take: '' }), lim = $state({ give: 60, take: 60 }), give = $state([]), take = $state([]), gc = $state(''), tc = $state(''), message = $state(''), theirs = $state(null);

  $effect(() => {
    if (!t) return;
    q = { give: '', take: '' }; lim = { give: 60, take: 60 }; give = []; take = []; gc = ''; tc = ''; message = ''; theirs = null;
    call('user_cards', t.to).then((r) => { if (ui.trade === t) { if (r.ok) theirs = r.groups; else { toast(r.error || 'Impossible de lire les cartes de ce joueur', 'error'); ui.trade = null; } } });
  });

  const mine = $derived(coll.cards.filter((c) => c.free_ids && c.free_ids.length).map((c) => ({ card: c, ids: c.free_ids })));
  const shown = (list, text) => list.filter((g) => !text || g.card.name.toLowerCase().includes(text.toLowerCase()))
    .sort((a, b) => rarityRank(a.card.rarity) - rarityRank(b.card.rarity) || b.card.reads - a.card.reads);
  const columns = $derived([
    { side: 'give', title: 'Tu donnes', chosen: give, groups: shown(mine, q.give), ready: true, none: "Tu n'as aucune carte disponible." },
    { side: 'take', title: 'Tu reçois', chosen: take, groups: shown(theirs || [], q.take), ready: !!theirs, none: `${t?.to} n'a aucune carte disponible.` },
  ]);
  const count = (g, chosen) => g.ids.filter((id) => chosen.includes(id)).length;
  function pick(side, g) { // un clic ajoute un exemplaire, encore un autre, puis retire tout (comme sur le site)
    const list = side === 'give' ? give : take, have = count(g, list);
    let next;
    if (have < g.ids.length) { if (list.length >= 10) return toast('10 cartes au maximum de chaque côté.'); next = [...list, g.ids.find((i) => !list.includes(i))]; }
    else next = list.filter((x) => !g.ids.includes(x));
    if (side === 'give') give = next; else take = next;
  }
  const num = (v) => Math.max(0, Math.floor(Number(v) || 0));
  const empty = () => (!give.length && !take.length && !num(gc) && !num(tc) ? "L'échange est vide : choisis au moins une carte ou des Wikiki." : '');
  const send = () => run(() => call('trade_send', t.to, give, take, num(gc), num(tc), message, t.counterOf), () => {
    toast(t.counterOf ? `Contre-proposition envoyée à ${t.to}.` : `Proposition envoyée à ${t.to}.`, 'good');
    ui.trade = null; collectionChanged(); refreshMeSoon(); go('/market');
    window.dispatchEvent(new CustomEvent('altwp:trades-changed'));
  });
</script>

<Sheet open={!!t} onclose={() => (ui.trade = null)} title={t ? (t.counterOf ? `Contre-proposition à ${t.to}` : `Échange avec ${t.to}`) : ''} wide>
  {#if t}
    {#if t.note}<p class="muted">{t.note}</p>{/if}
    <p class="muted fine">Touche une carte pour l'ajouter (encore une fois pour un autre exemplaire). Rangées de la plus rare à la plus commune.</p>
    <div class="sides">
      {#each columns as col (col.side)}
        <section class="col {col.side}">
          <h3 class="sec">{col.title} <small class="muted num">{col.chosen.length}/10</small></h3>
          <label class="search"><Icon name="search" /><input type="search" placeholder="Chercher une carte" bind:value={q[col.side]} oninput={() => (lim[col.side] = 60)} /></label>
          {#if !col.ready}<div class="skeleton" style="height:160px"></div>
          {:else}
            <div class="grid">
              {#each col.groups.slice(0, lim[col.side]) as g (g.card.cid + (g.card.shiny ? '*' : ''))}
                {@const n = count(g, col.chosen)}
                <Card card={{ ...g.card, copies: g.ids.length }} width={150} picked={n > 0} onclick={() => pick(col.side, g)}>{#if n}<span class="mark">{g.ids.length > 1 ? `${n}/${g.ids.length}` : '✓'}</span>{/if}</Card>
              {:else}<Empty title="Aucune carte" text={col.none} />{/each}
              {#if col.groups.length > lim[col.side]}<button class="btn small more" onclick={() => (lim[col.side] += 60)}>Afficher plus (encore {col.groups.length - lim[col.side]})</button>{/if}
            </div>
          {/if}
        </section>
      {/each}
    </div>
    <div class="coins">
      <label><Icon name="coin" />Wikiki offerts en plus<input class="field" type="number" inputmode="numeric" min="0" bind:value={gc} /></label>
      <label><Icon name="coin" />Wikiki demandés en plus<input class="field" type="number" inputmode="numeric" min="0" bind:value={tc} /></label>
    </div>
    <input class="field" maxlength="200" placeholder={`Un message pour ${t.to} (facultatif)`} bind:value={message} />
    <ConfirmButton variant="primary" block label="Envoyer la proposition" confirm={() => `Confirmer : ${plural(give.length, 'carte')} contre ${plural(take.length, 'carte')}`} check={empty} onconfirm={send} />
  {/if}
</Sheet>

<style>
  .fine { margin-bottom: 8px; }
  .sides { display: grid; gap: 12px; }
  .col { min-width: 0; }
  .col .search { margin-bottom: 8px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(92px, 1fr)); align-content: start; gap: 8px; height: 30dvh; overflow-y: auto; padding: 5px; margin: 0 -5px; }
  .more { grid-column: 1 / -1; }
  .mark { position: absolute; top: 6px; left: 6px; z-index: 3; padding: 0 8px; font: 700 11px/17px var(--sans); color: var(--on-ivory); background: var(--ivory); border-radius: 99px; }
  .coins { display: grid; gap: 10px; margin: 12px 0 10px; }
  .coins label { display: grid; grid-template-columns: auto 1fr; gap: 4px 8px; align-items: center; font-size: 13px; color: var(--muted); }
  .coins label :global(.i) { color: var(--gold); grid-row: 1; }
  .coins input { grid-column: 1 / -1; }
  .field { margin-bottom: 10px; }
  @media (min-width: 700px) { .coins, .sides { grid-template-columns: 1fr 1fr; } .grid { height: 38dvh; } }
</style>
