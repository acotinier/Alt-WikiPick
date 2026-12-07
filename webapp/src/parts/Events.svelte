<script>
  // Les événements du moment : la roue et l'objectif commun. Dates, tours et paliers viennent du jeu ; le panneau disparaît
  // quand il n'y a rien. Le serveur revérifie chaque clic avant de l'envoyer.
  import { untrack } from 'svelte';
  import { call } from '../lib/api.js';
  import { clock, fmt, plural } from '../lib/format.js';
  import { collectionChanged, nowSrv, refreshMe, run, toast, ui } from '../lib/store.svelte.js';
  import { season } from '../lib/season.svelte.js';
  import { tick } from '../lib/ticker.svelte.js';
  import Icon from '../ui/Icon.svelte';

  let wheel = $state.raw(null), goal = $state.raw(null), won = $state('');
  $effect(() => { void season.spins; untrack(() => call('wheel_get').then((r) => { if (r.ok) wheel = r.wheel; })); });
  call('goal_get').then((r) => { if (r.ok) goal = r.goal; });

  const hasWheel = $derived(!!wheel && (wheel.open || wheel.can));
  const hasGoal = $derived(!!goal && goal.tiers.length > 0);
  const until = (t) => { void tick.now; return clock(Math.max(0, t - nowSrv())); };
  const pct = $derived(goal ? Math.min(100, (100 * goal.total) / Math.max(1, goal.target)) : 0);

  const spin = () => run(() => call('wheel_spin'), (r) => {
    wheel = r.wheel; won = r.prize.title;
    toast(`La roue s'arrête sur : ${r.prize.title}`, 'good', 7000);
    refreshMe(); collectionChanged();
  });
  const claim = (t) => run(() => call('goal_claim', t.n), (r) => {
    goal = r.goal;
    if (r.cards.length) ui.haul = { title: r.title, cards: r.cards };
    else toast(r.reserve ? `${r.title} : réservé, le jeu te l'enverra.` : `${r.title} : c'est à toi !`, 'good');
    refreshMe(); collectionChanged();
  });
</script>

{#if hasWheel || hasGoal}
  <section class="panel events">
    <header class="ph"><h2>Événements</h2></header>
    <div class="pb">
      {#if hasWheel}
        <h3 class="sec">La roue {#if wheel.bonus}<small class="muted">{plural(wheel.bonus, 'tour offert', 'tours offerts')}</small>{/if}</h3>
        {#if won || wheel.won}<p class="won">Gagné : <b>{won || wheel.won}</b></p>{/if}
        {#if wheel.can}<button class="btn gold block spinb" onclick={spin}>Tourner la roue ({plural(wheel.tours, 'tour')})</button>
        {:else}<p class="muted fine">Pas de tour à jouer.{#if wheel.next > nowSrv()} Prochain dans {until(wheel.next)}.{/if}</p>{/if}
        <p class="prizes muted fine">À gagner : {wheel.prizes.map((p) => p.title).join(', ')}.</p>
      {/if}
      {#if hasGoal}
        <h3 class="sec">Objectif commun</h3>
        <p class="fine"><b class="num">{fmt(goal.total)}</b> / {fmt(goal.target)} paquets, dont <b class="num">{fmt(goal.mine)}</b> par toi{#if goal.end > nowSrv()}, fin dans {until(goal.end)}{/if}</p>
        <div class="meter"><i style:width="{pct}%"></i></div>
        <div class="list tiers">
          {#each goal.tiers as t (t.n)}
            <div class="tier" class:ready={t.claimable} class:dim={t.taken}>
              <div class="tx"><b>{t.title}</b><small class="muted num">à {fmt(t.at)} paquets{t.why && !t.taken ? ` · ${t.why}` : ''}</small></div>
              {#if t.claimable}<button class="btn gold small" onclick={() => claim(t)}>Récupérer</button>
              {:else if t.taken}<span class="okt" title="Récupérée"><Icon name="check" /></span>{/if}
            </div>
          {/each}
        </div>
        {#if goal.top.length}<p class="muted fine top">En tête : {goal.top.slice(0, 5).map((j) => `${j.name} (${fmt(j.packs)})`).join(', ')}</p>{/if}
      {/if}
    </div>
  </section>
{/if}

<style>
  .fine { margin: 6px 0; } .won { margin-bottom: 6px; } .won b { color: var(--gold); }
  .spinb { margin-bottom: 6px; }
  .tiers { margin-top: 8px; }
  .tier { display: flex; align-items: center; gap: 10px; padding: 6px 10px; background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); }
  .tier.ready { border-color: var(--gold); } .tier.dim { opacity: .6; }
  .tx { display: grid; flex: 1; min-width: 0; } .tx b { font-size: 13.5px; } .tx small { font-size: 12px; }
  .okt { color: var(--good); line-height: 0; }
</style>
