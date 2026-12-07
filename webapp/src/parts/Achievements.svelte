<script>
  // Les succès, par famille ; ce qui se réclame est en tête de chaque famille. Réclamer = un clic.
  import { call } from '../lib/api.js';
  import { fmt, plural } from '../lib/format.js';
  import { refreshMe, run, toast } from '../lib/store.svelte.js';
  import Icon from '../ui/Icon.svelte';

  let ach = $state.raw(null), err = $state('');
  export const reload = () => call('achievements_get').then((r) => { if (r.ok) ach = r; else if (!ach) err = r.error || 'Succès indisponibles.'; });
  reload();
  const claim = (code, title) => run(() => call('claim', 'succes', code), (r) => {
    const what = r.titles.length > 1 ? plural(r.titles.length, 'récompense') : r.titles[0] || title || 'Succès';
    toast(`${what} : +${fmt(r.gain)} Wikiki`, 'good'); refreshMe(); reload();
  });
  const pct = (s) => Math.min(100, Math.round((100 * s.done) / Math.max(1, s.goal)));
  const rank = (s) => (s.finished && !s.claimed ? 0 : s.claimed ? 2 : 1);
  const famItems = (f) => ach.items.filter((s) => s.family === f).sort((a, b) => rank(a) - rank(b));
</script>

<header class="ph">
  <h2>Succès</h2>
  {#if ach}<span class="count">{fmt(ach.earned)} / {fmt(ach.total)}, {fmt(ach.won)} Wikiki gagnés</span>{/if}
  <span class="sp"></span>
  {#if ach?.to_claim}<button class="btn small gold all" onclick={() => claim(null)}>Tout réclamer : {fmt(ach.to_claim)} W</button>{/if}
</header>
<div class="pb">
  {#if err}<p class="muted">{err}</p>
  {:else if !ach}<div class="skeleton" style="height:140px"></div>
  {:else}
    {#if ach.locked}<p class="muted fine">Les succès s'ouvrent quand tes quêtes de bienvenue sont terminées.</p>{/if}
    {#each ach.families as f}
      {@const lot = famItems(f)}
      {#if lot.length}
        <h3 class="sec">{f} <small class="muted num">{lot.filter((s) => s.claimed).length} / {lot.length}</small></h3>
        <div class="list">
          {#each lot as s (s.code)}
            <div class="ach" class:ready={s.finished && !s.claimed} class:done={s.claimed} class:dim={ach.locked}>
              <div class="tx"><b>{s.title}</b>{#if s.what}<small class="muted">{s.what}</small>{/if}
                {#if !s.claimed}<div class="meter"><i style:width="{pct(s)}%"></i></div>{#if s.goal > 1}<small class="muted num">{fmt(Math.min(s.done, s.goal))} / {fmt(s.goal)}</small>{/if}{/if}</div>
              <div class="side"><span class="gain">+{fmt(s.gain)} W</span>
                {#if s.claimed}<span class="okt"><Icon name="check" />Obtenu</span>{:else if s.finished && !ach.locked}<button class="btn gold small" onclick={() => claim(s.code, s.title)}>Réclamer</button>{/if}</div>
            </div>
          {/each}
        </div>
      {/if}
    {/each}
  {/if}
</div>

<style>
  .ach { display: flex; align-items: center; gap: 10px; padding: 7px 10px; background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); }
  .ach.ready { border-color: var(--gold); } .ach.done { opacity: .6; } .ach.dim { opacity: .5; }
  .tx { display: grid; gap: 2px; flex: 1; min-width: 0; } .tx b { font-size: 13.5px; } .tx small { font-size: 12px; }
  .side { display: grid; justify-items: end; gap: 4px; }
  .gain { color: var(--gold); font-weight: 600; font-size: 12.5px; white-space: nowrap; }
  .okt { display: inline-flex; align-items: center; gap: 5px; color: var(--good); font-weight: 600; font-size: 12.5px; }
</style>
