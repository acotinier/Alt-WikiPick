<script>
  // L'apparence de ton profil : seulement ce que tu as gagné (un clic le porte, un second le retire).
  // La couleur du pseudo est réservée par le jeu aux abonnés WIKI-PRO : proposée à eux seuls, et refusée par le serveur aux autres.
  import { call } from '../lib/api.js';
  import { run, toast } from '../lib/store.svelte.js';

  const KINDS = [['back', 'Dos de carte'], ['frame', 'Cadre de photo'], ['font', 'Écriture du pseudo'], ['logo', 'Logo à côté du pseudo'], ['background', 'Fond du profil'], ['emblem', 'Badge']];
  let d = $state.raw(null), err = $state(''), c1 = $state('#8cb2ff'), c2 = $state('#f2c35a'), grad = $state(false);
  const load = () => call('style_get').then((r) => { if (!r.ok) { err = r.error || 'Apparence indisponible.'; return; } d = r; if (r.style.color) c1 = r.style.color; if (r.style.color2) { c2 = r.style.color2; grad = true; } });
  load();
  const nothing = $derived(d && KINDS.every(([k]) => !d.style.owned[k].length));
  const wear = (kind, key) => run(() => call('style_wear', kind, d.style.worn[kind] === key ? '' : key), (r) => {
    d = { ...d, style: { ...d.style, worn: { ...d.style.worn, [r.kind]: r.key } } };
    toast(r.key ? 'Porté sur ton profil.' : 'Retiré.', 'good');
  });
  const colors = () => run(() => call('style_colors', c1, grad ? c2 : ''), () => toast('Couleur du pseudo enregistrée.', 'good'));
</script>

{#if err}<p class="muted">{err}</p>
{:else if !d}<div class="skeleton" style="height:140px"></div>
{:else}
  {#if nothing}<p class="muted">Rien à porter pour l'instant : les objets se gagnent au Season Pass, aux trophées et aux événements.</p>{/if}
  {#each KINDS as [kind, label]}
    {#if d.style.owned[kind].length}
      <h3 class="sec">{label}</h3>
      <div class="chips">{#each d.style.owned[kind] as o (o.key)}<button class="chip plain" class:on={d.style.worn[kind] === o.key} aria-pressed={d.style.worn[kind] === o.key} onclick={() => wear(kind, o.key)}>{o.name}</button>{/each}</div>
    {/if}
  {/each}
  <h3 class="sec">Couleur du pseudo</h3>
  {#if d.pro}
    <div class="row">
      <input type="color" aria-label="Couleur du pseudo" bind:value={c1} />
      <label class="check"><input type="checkbox" bind:checked={grad} />Dégradé</label>
      {#if grad}<input type="color" aria-label="Seconde couleur" bind:value={c2} />{/if}
      <button class="btn small primary" onclick={colors}>Enregistrer</button>
    </div>
  {:else}<p class="muted fine">Réservée par le jeu aux abonnés WIKI-PRO.</p>{/if}
{/if}
