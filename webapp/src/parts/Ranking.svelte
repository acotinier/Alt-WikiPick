<script>
  // Le classement des joueurs, sur la période choisie.
  import { call } from '../lib/api.js';
  import { color, duration, fmt } from '../lib/format.js';
  import { go } from '../lib/router.svelte.js';
  import { app, coll } from '../lib/store.svelte.js';

  const LABEL = { semaine: 'cette semaine', mois: 'ce mois-ci', tout: 'depuis le début' };
  let period = $state('tout'), data = $state.raw(null), err = $state('');
  $effect(() => { const p = period; data = null; err = ''; call('load_ranking', p).then((r) => { if (p === period) { if (r.ok) data = r; else err = r.error || 'Classement indisponible'; } }); });

  const mine = $derived(data ? data.top.find((x) => x.me) : null);
  const own = $derived(coll.rank || {});
  const order = ['M', 'L', 'UR', 'SR', 'R', 'PC', 'C'];
  const rule = $derived(!data ? '' : data.rule === 'acquis'
    ? `Seules comptent les cartes ouvertes en paquet ou remportées aux enchères pendant la période, et encore dans ta collection.${data.reset_in ? ` Remise à zéro dans ${duration(data.reset_in)}.` : ''}`
    : data.rule === 'glissant' ? 'Sur une semaine ou un mois, seules comptent les cartes obtenues pendant la période.' : '');
</script>

<header class="ph">
  <h2>Classement</h2>
  <span class="sp"></span>
  <select class="period" aria-label="Période du classement" bind:value={period}><option value="semaine">Cette semaine</option><option value="mois">Ce mois-ci</option><option value="tout">Depuis le début</option></select>
</header>
<div class="pb">
  {#if err}<p class="muted">{err}</p>
  {:else if !data}<div class="skeleton" style="height:200px"></div>
  {:else}
    <p class="mine">
      {#if period === 'tout' && own.rank}<b class="num">#{fmt(own.rank)}</b> sur {fmt(own.total)} joueurs, {fmt(own.points)} points.{#if own.toNext != null && own.nextName}{' '}Encore {fmt(own.toNext)} points pour dépasser {own.nextName}.{/if}
      {:else if mine}<b class="num">#{fmt(mine.rank)}</b> {LABEL[period]}, {fmt(mine.points)} points.
      {:else}Tu n'apparais pas dans le classement affiché.{/if}
    </p>
    <ol class="table">
      {#each data.top as x (x.rank + x.name)}
        <li class="row-r" class:me={x.me}>
          <span class="rk num">{x.rank}</span>
          <span class="who"><button class="link serif" onclick={() => go(`/player/${x.name}`)}>{x.name}</button>{#if x.guild}<small class="muted">{x.guild}</small>{/if}</span>
          <span class="muted num cards">{fmt(x.cards)} cartes</span>
          <span class="pts num">{fmt(x.points)}</span>
        </li>
      {:else}<li class="muted">Personne n'est encore classé.</li>{/each}
    </ol>
    <details class="rules">
      <summary>Comment les points sont comptés</summary>
      <p class="muted fine">Plus une carte est rare, plus elle rapporte. À points égaux, celui qui possède le plus de cartes passe devant. {rule}</p>
      <div class="legend">{#each order.filter((k) => data.points[k] != null) as k}<span style:--c={color(k)}>{app.names[k] || k} {fmt(data.points[k])}</span>{/each}{#if data.chroma_points}<span style="--c:var(--text)">Chromatique {fmt(data.chroma_points)}</span>{/if}</div>
    </details>
  {/if}
</div>

<style>
  .period { width: auto; min-height: 30px; font-size: 12.5px; }
  .mine { font-size: 13px; margin-bottom: 8px; } .mine b { font: 600 20px var(--serif); color: var(--ivory); }
  .table { margin: 0; padding: 0; list-style: none; }
  .row-r { display: grid; grid-template-columns: 30px minmax(0, 1fr) auto auto; align-items: baseline; gap: 8px; padding: 5px 6px; border-bottom: 1px solid var(--line); font-size: 13px; }
  .row-r.me { background: var(--ink-3); box-shadow: inset 2px 0 0 var(--ivory); }
  .rk { color: var(--muted); } .row-r:nth-child(1) .rk { color: var(--gold); font-weight: 700; } .row-r:nth-child(2) .rk, .row-r:nth-child(3) .rk { color: var(--text); font-weight: 700; }
  .who { display: flex; align-items: baseline; gap: 6px; min-width: 0; flex-wrap: wrap; }
  .who .link { color: var(--text); font-weight: 600; font-size: 14px; overflow-wrap: anywhere; } .who small { font-size: 11.5px; }
  .cards { font-size: 12px; } .pts { font-weight: 600; text-align: right; }
  .rules { margin-top: 10px; font-size: 12.5px; } .rules summary { cursor: pointer; color: var(--ivory); }
  .legend { display: flex; flex-wrap: wrap; gap: 3px 12px; margin-top: 6px; }
  .legend span { display: inline-flex; align-items: center; gap: 6px; } .legend span::before { content: ""; width: 7px; height: 7px; transform: rotate(45deg); background: var(--c); }
</style>
