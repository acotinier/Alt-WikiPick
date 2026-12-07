<script>
  // Ce qui se réclame chaque jour : série de connexion, quêtes du jour, quêtes de bienvenue. Tout arrive déjà avec le profil
  // (aucun appel en plus). Réclamer = un clic : le serveur vérifie tout.
  import { call } from '../lib/api.js';
  import { clock, color, fmt, plural } from '../lib/format.js';
  import { app, collectionChanged, refreshMe, run, toast } from '../lib/store.svelte.js';
  import { tick } from '../lib/ticker.svelte.js';
  import Icon from '../ui/Icon.svelte';

  let { onclaim = () => {} } = $props();
  const rw = $derived(app.rewards || {});
  const ICON = { wikiki: 'coin', paquet: 'pack', dore: 'pack', minipack: 'pack', carte: 'cards' };
  // secondes restantes depuis la lecture du profil (l'horloge commune fait bouger les chiffres)
  const until = (secs) => clock(Math.max(0, secs - (tick.now - app.meAt) / 1000));
  const pct = (done, goal) => Math.min(100, Math.round((100 * done) / Math.max(1, goal)));
  const prog = (done, goal, fin) => (goal > 1 ? `${fmt(Math.min(done, goal))} / ${fmt(goal)}` : fin ? "C'est fait" : 'Pas encore');

  function claimed(r, fallback) {
    const what = r.titles.length > 1 ? `${r.titles.length} récompenses` : r.titles[0] || fallback;
    toast(`${what} : ${r.packs ? plural(r.gain, 'paquet') + ' offert' + (r.gain > 1 ? 's' : '') : '+' + fmt(r.gain) + ' Wikiki'}`, 'good');
    if (r.gift) setTimeout(() => toast("Bienvenue terminée : un paquet doré de 20 cartes t'attend dans Paquets !", 'good'), 900);
    refreshMe(); onclaim();
  }
  const claimQuest = (q) => run(() => call('claim', 'quete', q.packs ? 2 : 1), (r) => claimed(r, q.title));
  const claimWelcome = (code, title) => run(() => call('claim', 'bienvenue', code), (r) => claimed(r, title));
  const claimStreak = () => run(() => call('claim', 'serie'), (r) => {
    toast(`Jour ${r.day} : ${r.text} !` + (r.kind === 'minipack' ? " Il t'attend dans l'Arène." : r.kind === 'dore' ? " Il t'attend dans Paquets." : r.kind === 'carte' ? ' Elle est dans ta collection.' : ''), 'good');
    refreshMe(); if (r.kind === 'carte') collectionChanged();
  });
  const toClaim = $derived((rw.welcome || []).filter((w) => w.finished && !w.claimed));
</script>

<header class="ph"><h2>Aujourd'hui</h2>{#if rw.streak}<span class="count">série : {rw.streak.done} / 7</span>{/if}</header>
<div class="pb">
  {#if rw.streak}
    {@const e = rw.streak}
    <h3 class="sec">Série de connexion</h3>
    <div class="days" class:closed={!e.open || e.wait}>
      {#each e.days as g, i}
        {@const n = i + 1}{@const today = n === e.day && e.open && !e.wait}
        <div class="day" class:done={n <= e.done} class:today class:grand={n === 7} title={g.text}>
          <small class="num">J{n}</small>
          {#if g.kind === 'carte' && g.card}<span class="dcard" style:--c={color(g.card.rarity)} style:background-image={g.card.img ? `url("${g.card.img}")` : null}></span>
          {:else}<span class="dic k-{g.kind}"><Icon name={ICON[g.kind] || 'pack'} /></span>{/if}
          <span class="dt">{g.text}</span>
          {#if n <= e.done}<span class="ok"><Icon name="check" /></span>{/if}
        </div>
      {/each}
    </div>
    {#if !e.open}<p class="muted fine">La série n'est pas encore ouverte : reviens bientôt.</p>
    {:else if e.wait}<p class="muted fine">Ton compte doit avoir 48 h : encore {until(e.wait)}</p>
    {:else if e.ready}<button class="btn gold block streakb" onclick={claimStreak}>Récupérer le jour {e.day}</button>
    {:else}<p class="muted fine">Prochaine récompense dans {until(e.next)}. Un jour manqué et la série repart au jour 1.</p>{/if}
  {/if}

  {#if (rw.quests || []).length}
    <h3 class="sec">Quêtes du jour</h3>
    <div class="list quests">
      {#each rw.quests as q}
        <article class="q" class:ready={q.finished && !q.claimed && !q.locked} class:dim={q.claimed || q.locked}>
          <div class="tx"><b>{q.title}</b><small class="muted">{q.locked ? 'Termine tes quêtes de bienvenue pour l’ouvrir.' : q.what}</small>
            <div class="meter"><i style:width="{pct(q.done, q.goal)}%"></i></div>
            <small class="muted num">{prog(q.done, q.goal, q.finished)}{q.next ? `, nouvelle quête dans ${until(q.next)}` : ''}</small></div>
          <div class="side"><span class="gain">{q.packs ? plural(q.gain, 'Mini-Pack') : `${fmt(q.gain)} W`}</span>
            {#if q.claimed}<span class="okt"><Icon name="check" />Réclamée</span>
            {:else if q.finished && !q.locked}<button class="btn gold small" onclick={() => claimQuest(q)}>Réclamer</button>{/if}</div>
        </article>
      {/each}
    </div>
  {/if}

  {#if (rw.welcome || []).some((w) => !w.claimed)}
    <h3 class="sec">Bienvenue ({rw.welcome.filter((w) => w.finished).length} / {rw.welcome.length})</h3>
    <p class="muted fine">Au bout, un paquet doré de 20 cartes t'est offert.</p>
    <div class="list welcome">
      {#each rw.welcome as w}
        <div class="q" class:dim={w.claimed}>
          <div class="tx"><b>{w.title}</b>{#if w.what}<small class="muted">{w.what}</small>{/if}<div class="meter"><i style:width="{pct(w.done, w.goal)}%"></i></div></div>
          <div class="side"><span class="gain">+{fmt(w.gain)} W</span>
            {#if w.claimed}<span class="okt"><Icon name="check" /></span>
            {:else if w.finished}<button class="btn gold small" onclick={() => claimWelcome(w.code, w.title)}>Réclamer</button>{/if}</div>
        </div>
      {/each}
    </div>
    {#if toClaim.length > 1}<button class="btn gold block" style="margin-top:8px" onclick={() => claimWelcome(null)}>Tout réclamer : {fmt(toClaim.reduce((t, w) => t + w.gain, 0))} Wikiki</button>{/if}
  {/if}
</div>

<style>
  .days { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 5px; margin-bottom: 8px; }
  .days.closed { opacity: .5; }
  .day { position: relative; display: grid; justify-items: center; align-content: start; gap: 3px; padding: 5px 3px; text-align: center; background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); }
  .day.done { border-color: color-mix(in srgb, var(--good) 40%, transparent); }
  .day.today { border-color: var(--gold); box-shadow: 0 0 0 1px var(--gold); }
  .day.grand { grid-column: span 2; border-color: rgba(242, 195, 90, .45); }
  .day small { font-size: 11px; color: var(--muted); }
  .dic { font-size: 18px; color: var(--ivory); line-height: 0; } .dic.k-wikiki, .dic.k-dore { color: var(--gold); }
  .dcard { width: 20px; aspect-ratio: 5 / 7; border: 1px solid var(--c); border-radius: 3px; background: #030b08 center / cover no-repeat; }
  .dt { font-size: 10.5px; line-height: 1.25; overflow-wrap: anywhere; }
  .ok { position: absolute; top: 3px; right: 3px; font-size: 11px; color: var(--good); line-height: 0; }
  .q { display: flex; align-items: center; gap: 10px; padding: 7px 10px; background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); }
  .q.ready { border-color: var(--gold); } .q.dim { opacity: .6; }
  .tx { display: grid; gap: 2px; flex: 1; min-width: 0; } .tx b { font-size: 13.5px; } .tx small { font-size: 12px; }
  .side { display: grid; justify-items: end; gap: 4px; }
  .gain { color: var(--gold); font-weight: 600; font-size: 12.5px; white-space: nowrap; }
  .okt { display: inline-flex; align-items: center; gap: 5px; color: var(--good); font-weight: 600; font-size: 12.5px; }
</style>
