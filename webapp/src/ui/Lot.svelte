<script>
  // Les cartes d'un lot. En tuile : la grande carte défile (flèches, vignettes, survol d'une vignette). En ligne (`row`) :
  // les vignettes seules, et le survol à la souris en montre un aperçu en grand (popover natif : jamais coupé par une liste).
  import Card from './Card.svelte';
  import Icon from './Icon.svelte';
  let { lot, onopen, row = false, width = 250 } = $props();
  let i = $state(0), peek = $state.raw(null), pop = $state(null), strip = $state(null);
  const cards = $derived(lot.cards || []);
  const at = $derived(Math.min(i, Math.max(0, cards.length - 1)));
  const step = (d) => (i = (at + d + cards.length) % cards.length);

  // la vignette choisie reste visible dans la bande (sans faire défiler la page, contrairement à scrollIntoView)
  $effect(() => { const el = strip?.children[at]; if (el && !row) strip.scrollLeft = el.offsetLeft - (strip.clientWidth - el.offsetWidth) / 2; });
  $effect(() => { pop?.showPopover?.(); });

  function show(target, k) {
    if (!row) { i = k; return; }
    const r = target.getBoundingClientRect();
    peek = { card: cards[k], x: Math.max(8, Math.min(r.left + r.width / 2 - 90, innerWidth - 188)), y: r.top > 270 ? r.top - 262 : r.bottom + 8 };
  }
</script>

{#if cards.length}
  <div class="lotv" class:row>
    {#if !row}
      <div class="big">
        {#key at}<Card card={cards[at]} {width} onclick={() => onopen(cards[at])} />{/key}
        {#if cards.length > 1}
          <button type="button" class="arrow prev" aria-label="Carte précédente du lot" onclick={() => step(-1)}><Icon name="back" /></button>
          <button type="button" class="arrow next" aria-label="Carte suivante du lot" onclick={() => step(1)}><Icon name="back" /></button>
        {/if}
      </div>
    {/if}
    {#if !row}<span class="pos num" aria-live="polite">Lot, {at + 1} sur {cards.length}</span>{/if}
    <div class="strip" bind:this={strip}>
      {#each cards as c, k}
        <!-- svelte-ignore a11y_no_static_element_interactions -->
        <span class="t" class:on={!row && k === at} onpointerenter={(e) => e.pointerType === 'mouse' && show(e.currentTarget, k)}
          onpointerleave={() => (peek = null)} onfocusin={(e) => e.target.matches(':focus-visible') && show(e.currentTarget, k)} onfocusout={() => (peek = null)}>
          <Card card={c} mini onclick={() => { peek = null; if (row) onopen(c); else i = k; }} />
        </span>
      {/each}
    </div>
  </div>
{/if}
{#if peek}
  <div class="peek" popover="manual" bind:this={pop} style:left="{peek.x}px" style:top="{peek.y}px">{#key peek.card}<Card card={peek.card} width={250} />{/key}</div>
{/if}

<style>
  /* minmax(0, 1fr) : sans lui, la taille intrinsèque d'une carte (270 px) élargit une tuile étroite */
  .lotv { display: grid; grid-template-columns: minmax(0, 1fr); gap: 5px; min-width: 0; }
  .big { position: relative; min-width: 0; }
  .arrow { position: absolute; top: 40%; z-index: 4; display: grid; place-items: center; width: 30px; height: 30px; padding: 0; font-size: 16px; color: #fff; background: rgba(5, 7, 11, .72); border: 1px solid rgba(255, 255, 255, .25); border-radius: 50%; cursor: pointer; }
  .arrow:hover { background: rgba(5, 7, 11, .92); }
  .prev { left: 4px; } .next { right: 4px; } .next :global(.i) { transform: scaleX(-1); }
  .pos { justify-self: center; padding: 0 9px; font: 600 11px/17px var(--sans); white-space: nowrap; color: var(--on-ivory); background: var(--ivory); border-radius: 99px; }
  .strip { position: relative; display: flex; gap: 4px; min-width: 0; padding: 3px 2px; overflow-x: auto; scrollbar-width: thin; }
  .t { flex: none; width: 30px; border-radius: 8px; }
  .t.on { outline: 2px solid var(--ivory); outline-offset: 1px; }
  .peek { position: fixed; inset: auto; width: 180px; margin: 0; padding: 0; overflow: visible; background: none; border: 0; pointer-events: none; }
</style>
