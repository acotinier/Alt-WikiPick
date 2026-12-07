<script>
  // Tout ce qui se gagne sur une page : le Season Pass, ce qui se réclame aujourd'hui et les événements, les succès et trophées.
  import Achievements from '../parts/Achievements.svelte';
  import Daily from '../parts/Daily.svelte';
  import Events from '../parts/Events.svelte';
  import Season from '../parts/Season.svelte';
  import Trophies from '../parts/Trophies.svelte';

  let ach = $state(null);
</script>

<div class="board progress">
  <section class="panel season-p"><Season /></section>
  <div class="col">
    <section class="panel daily"><Daily onclaim={() => ach?.reload()} /></section>
    <Events />
  </div>
  <div class="col">
    <section class="panel ach-p"><Achievements bind:this={ach} /></section>
    <section class="panel troph-p"><Trophies /></section>
  </div>
</div>

<style>
  .col { display: grid; gap: var(--gap); min-width: 0; min-height: 0; }
  @media (min-width: 1000px) {
    .progress { grid-template-columns: minmax(0, 6fr) minmax(0, 5fr) minmax(0, 5fr); }
    .col { grid-auto-rows: minmax(0, 1fr); }
  }
</style>
