<script>
  // La liste de souhaits du site. Ajouter se fait depuis la fiche d'une carte ; ici on retire et on ouvre les fiches.
  import { call } from '../lib/api.js';
  import { fmt, plural } from '../lib/format.js';
  import { openCard, run, toast } from '../lib/store.svelte.js';
  import Card from '../ui/Card.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Empty from '../ui/Empty.svelte';

  let items = $state.raw(null), err = $state('');
  call('wishlist_get').then((r) => { if (r.ok) items = r.items; else err = r.error || 'Souhaits indisponibles.'; });
  const remove = (w) => run(() => call('wish_set', w.card.cid, false, w.card), () => { items = items.filter((x) => x !== w); toast('Retirée de tes souhaits.', 'good'); });
</script>

{#if err}<p class="muted">{err}</p>
{:else if !items}<div class="skeleton" style="height:160px"></div>
{:else if !items.length}<Empty title="Aucun souhait" text="Ouvre la fiche d'une carte et ajoute-la : le jeu te prévient quand elle passe aux enchères." />
{:else}
  <p class="muted">{plural(items.length, 'carte souhaitée', 'cartes souhaitées')}</p>
  <div class="wg">
    {#each items as w (w.card.cid + w.chroma)}
      <div class="w">
        <Card card={w.card} onclick={() => openCard(w.card)} />
        <small class="muted">{w.chroma ? 'En chromatique. ' : ''}{w.auctions ? `${plural(w.auctions, 'enchère')} en cours. ` : ''}{w.owned ? `Tu en as ${fmt(w.owned)}.` : ''}</small>
        <ConfirmButton small block label="Retirer" confirm="Confirmer" onconfirm={() => remove(w)} />
      </div>
    {/each}
  </div>
{/if}

<style>
  .wg { display: grid; grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); gap: 12px; margin-top: 10px; }
  .w { display: grid; align-content: start; gap: 6px; min-width: 0; }
  small { font-size: 12px; min-height: 1em; }
</style>
