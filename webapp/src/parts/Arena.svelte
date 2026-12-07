<script>
  // L'arène en un panneau : ton quota de combats, ton Mini-Pack, tes derniers duels.
  // Le rejeu des duels à deux n'est pas dans la version web : pour combattre, wiki-pick.com (ou l'appli de bureau).
  import { clock, ago, fmt, plural } from '../lib/format.js';
  import { call } from '../lib/api.js';
  import { collectionChanged, nowSrv, openCard, refreshMeSoon, run } from '../lib/store.svelte.js';
  import { tick } from '../lib/ticker.svelte.js';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Icon from '../ui/Icon.svelte';

  let { info, err = '' } = $props(); // lu par la page : les amis en ligne en viennent aussi
  let prize = $state(null), left = $state(null);
  const reset = $derived(info ? (void tick.now, Math.max(0, Math.round(info.next - nowSrv()))) : 0);
  const chests = $derived(left ?? info?.chests ?? 0);
  const openChest = () => run(() => call('combat_chest'), (r) => { prize = r; left = r.left; refreshMeSoon(); if (r.card) collectionChanged(); });
</script>

<header class="ph">
  <h2>Arène</h2>
  {#if info}<span class="count">{info.left} / {info.total} combats{info.next > 0 ? `, retour dans ${clock(reset)}` : ''}</span>{/if}
  <span class="sp"></span>
  <a class="btn small ghost" href="https://wiki-pick.com" target="_blank" rel="noopener noreferrer"><Icon name="sword" />Combattre sur le site</a>
</header>
<div class="pb">
  {#if err}<p class="muted">{err}</p>
  {:else if !info}<div class="skeleton" style="height:90px"></div>
  {:else}
    {#if prize}
      <div class="prize">
        {#if prize.card}<div class="pc"><Card card={prize.card} width={150} onclick={() => openCard(prize.card)} /></div>{/if}
        <p><b class="serif">Mini-Pack ouvert : {prize.kind === 'packs' ? plural(prize.n, 'paquet') : `+${fmt(prize.n)} Wikiki`}</b><br /><span class="muted">{prize.left ? `Il t'en reste ${plural(prize.left, 'autre')}.` : 'Rejoue pour en mériter un autre.'}</span></p>
      </div>
    {/if}
    {#if chests > 0}
      <div class="chest"><span>{chests > 1 ? `${chests} Mini-Packs t'attendent` : "Un Mini-Pack t'attend"}</span><ConfirmButton small variant="gold" label="Ouvrir le Mini-Pack" onconfirm={openChest} /></div>
    {:else if !prize}
      <p class="muted">Prochain Mini-Pack : {info.chest_all - info.chest_left} / {info.chest_all} combats joués.</p>
      <div class="meter"><i style:width="{Math.min(100, Math.round((100 * (info.chest_all - info.chest_left)) / info.chest_all))}%"></i></div>
    {/if}
    <div class="list hist">{#each info.history as h}
      <div class="item" class:win={h.me > h.them}><b>{h.me > h.them ? 'Victoire' : 'Défaite'}</b><span class="num">{h.me} à {h.them}</span><span class="muted">{h.defended ? 'défié par' : 'contre'} {h.opponent}</span><span class="sp"></span><span class="gain num">{h.gain ? `+${fmt(h.gain)}` : ''}</span><small class="muted">{ago(h.when, nowSrv())}</small></div>
    {/each}</div>
  {/if}
</div>

<style>
  .chest { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; padding: 8px 10px; border: 1px solid rgba(242, 195, 90, .45); border-radius: var(--rad-m); }
  .prize { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; animation: pop .5s var(--spring); } .pc { width: 74px; flex: none; }
  .meter { margin-top: 5px; }
  .hist { margin-top: 8px; }
  .hist .item { flex-wrap: wrap; gap: 4px 10px; min-height: 0; font-size: 13px; } .hist b { color: #ff9c9c; } .hist .win b { color: var(--good); }
  .gain { color: var(--gold); font-weight: 600; }
</style>
