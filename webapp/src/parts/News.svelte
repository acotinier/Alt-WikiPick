<script>
  // Les notes de version d'Alt-WikiPick (fichier local). Celles du site lui-même sont sur wiki-pick.com/nouveautes : un lien, pas une copie.
  import { call } from '../lib/api.js';
  import Empty from '../ui/Empty.svelte';
  import Icon from '../ui/Icon.svelte';
  const KIND = { new: 'Nouveau', better: 'Amélioré', fix: 'Corrigé' };
  let news = $state(null), failed = $state(false);
  call('news_get').then((r) => { if (r && r.ok) news = r; else failed = true; });
  const day = (s) => new Date(s + 'T12:00:00').toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' });
</script>

{#if failed}
  <Empty title="Nouveautés indisponibles" text="Réessaie dans un instant." />
{:else if !news}
  <div class="skeleton" style="height:220px"></div>
{:else}
  <a class="site" href={news.site_url} target="_blank" rel="noopener noreferrer"><Icon name="out" /><span>Les mises à jour de wiki-pick.com<small>Les notes du jeu lui-même, sur le site</small></span></a>
  {#each news.versions as v, i (v.version)}
    <article class="ver" class:latest={i === 0}>
      <header><b class="serif num">{v.version}</b><span class="muted">{day(v.date)}</span>{#if i === 0}<em>Dernière</em>{/if}</header>
      <h2 class="serif">{v.title}</h2>
      <ul>{#each v.items as it}<li><span class="k {it.kind}">{KIND[it.kind]}</span><p>{it.text}</p></li>{/each}</ul>
    </article>
  {/each}
{/if}

<style>
  .site { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; padding: 10px 12px; color: inherit; text-decoration: none; background: var(--ink-2); border: 1px solid var(--line-2); border-radius: var(--rad-m); }
  .site :global(.i) { font-size: 20px; color: var(--ivory); } .site span { display: grid; font-weight: 500; } .site small { color: var(--muted); font-weight: 400; font-size: 12.5px; }
  .ver { padding: 14px 0; border-top: 1px solid var(--line-2); }
  header { display: flex; align-items: baseline; gap: 10px; } header b { font-size: 22px; color: var(--ivory); }
  header em { margin-left: auto; font: 600 11px var(--sans); font-style: normal; color: var(--on-ivory); background: var(--ivory); padding: 2px 10px; border-radius: 99px; }
  h2 { margin: 4px 0 10px; font: 600 18px/1.25 var(--serif); }
  ul { display: grid; gap: 8px; margin: 0; padding: 0; list-style: none; }
  li { display: grid; grid-template-columns: 78px minmax(0, 1fr); gap: 10px; align-items: baseline; }
  li p { font-size: 14px; line-height: 1.45; }
  .k { justify-self: start; padding: 1px 9px; font: 600 11.5px/18px var(--sans); border: 1px solid var(--line-2); border-radius: 99px; color: var(--muted); }
  .k.new { color: var(--ivory); border-color: color-mix(in srgb, var(--ivory) 50%, transparent); } .k.fix { color: var(--good); border-color: color-mix(in srgb, var(--good) 45%, transparent); }
</style>
