<script>
  // Tes albums du site : les créer, les ouvrir, les ranger, les mettre en avant, les supprimer, vider une page.
  // Avec `ids` (des exemplaires choisis dans la Collection), un clic sur un album les y colle.
  // ponytail: couverture, mise en page et textes se règlent sur wiki-pick.com ; à ajouter ici s'ils sont demandés.
  import { call } from '../lib/api.js';
  import { fmt, plural } from '../lib/format.js';
  import { openCard, run, toast } from '../lib/store.svelte.js';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';

  let { ids = null, onfilled = () => {} } = $props();
  let list = $state.raw(null), err = $state(''), album = $state.raw(null);
  const load = () => call('albums_get').then((r) => { if (r.ok) list = r; else err = r.error || 'Albums indisponibles.'; });
  load();

  const open = (a) => call('album_get', a.id).then((r) => { if (r.ok) album = r.album; else toast(r.error || 'Album indisponible', 'error'); });
  const create = () => run(() => call('album_create'), () => { toast('Album créé.', 'good'); load(); });
  const remove = (a) => run(() => call('album_delete', a.id), () => { toast('Album supprimé.', 'good'); load(); });
  const feature = (a) => run(() => call('album_feature', a.id), () => load());
  const move = (i, d) => run(() => { const o = list.albums.map((a) => a.id); [o[i], o[i + d]] = [o[i + d], o[i]]; return call('album_order', o); }, () => load());
  const fill = (a) => run(() => call('album_fill', a.id, ids), (r) => {
    toast(`${plural(r.placed, 'carte collée', 'cartes collées')} dans « ${a.name} »${r.already ? `, ${r.already} déjà là` : ''}${r.no_room ? `, ${r.no_room} sans place` : ''}.`, r.placed ? 'good' : 'error', 6000);
    onfilled();
  });
  const clear = (p) => run(() => call('album_clear_page', album.id, p.id), () => open(album));
</script>

{#if err}<p class="muted">{err}</p>
{:else if !list}<div class="skeleton" style="height:140px"></div>
{:else if album}
  <button class="btn small ghost" onclick={() => { album = null; load(); }}>Tous les albums</button>
  <h3 class="sec">{album.name}</h3>
  {#each album.pages as p, i (p.id)}
    <div class="page">
      <div class="phd"><b>Page {i + 1}{p.title ? ` : ${p.title}` : ''}</b>{#if p.cards.length}<ConfirmButton small variant="danger" label="Vider la page" confirm="Confirmer" onconfirm={() => clear(p)} />{/if}</div>
      {#if p.text}<p class="muted fine">{p.text}</p>{/if}
      {#if p.cards.length}<div class="pg">{#each p.cards as c}<Card card={c} onclick={() => openCard(c)} />{/each}</div>
      {:else}<p class="muted fine">Page sans carte.</p>{/if}
    </div>
  {:else}<p class="muted">Cet album est vide : colle des cartes depuis la Collection (« Sélectionner »).</p>{/each}
{:else}
  {#if ids}<p class="muted">Choisis l'album : {plural(ids.length, 'carte')} à coller dans les places libres.</p>{/if}
  <div class="list">
    {#each list.albums as a, i (a.id)}
      <div class="item al">
        <div class="tx"><b>{a.name}</b><small class="muted num">{plural(a.cards, 'carte')}{a.featured ? ' · mis en avant' : ''}</small></div>
        {#if ids}<button class="btn small primary fillb" onclick={() => fill(a)}>Coller ici</button>
        {:else}
          <button class="btn small openb" onclick={() => open(a)}>Ouvrir</button>
          {#if !a.featured}<button class="btn small" onclick={() => feature(a)}>Mettre en avant</button>{/if}
          <button class="btn small" disabled={i === 0} aria-label="Monter {a.name}" onclick={() => move(i, -1)}>↑</button>
          <button class="btn small" disabled={i === list.albums.length - 1} aria-label="Descendre {a.name}" onclick={() => move(i, 1)}>↓</button>
          <ConfirmButton small variant="danger" label="Supprimer" confirm="Confirmer" onconfirm={() => remove(a)} />
        {/if}
      </div>
    {:else}<p class="muted">Tu n'as pas encore d'album.</p>{/each}
  </div>
  {#if !list.max_albums || list.albums.length < list.max_albums}<button class="btn block createb" style="margin-top:12px" onclick={create}>Créer un album</button>
  {:else}<p class="muted fine">{fmt(list.max_albums)} albums au plus.</p>{/if}
{/if}

<style>
  .al { flex-wrap: wrap; gap: 6px; }
  .tx { display: grid; flex: 1; min-width: 120px; } .tx b { overflow-wrap: anywhere; }
  .page { margin-bottom: 14px; }
  .phd { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 6px; }
  .pg { display: grid; grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); gap: 10px; }
</style>
