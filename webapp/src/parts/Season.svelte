<script>
  // Le Season Pass (un panneau de la page Récompenses) : la récompense choisie en grand, les niveaux en grille dessous.
  // Récupérer = un clic par niveau. Les récompenses réservées aux abonnés WIKI-PRO ne se récupèrent pas sans l'être : le serveur le refuse aussi.
  import { call } from '../lib/api.js';
  import { clock, color, fmt, plural } from '../lib/format.js';
  import { app, collectionChanged, run, toast, ui } from '../lib/store.svelte.js';
  import { endlessLeft, levelProgress, levelState, loadSeason, season } from '../lib/season.svelte.js';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import Empty from '../ui/Empty.svelte';
  import Icon from '../ui/Icon.svelte';
  import RewardArt from '../ui/RewardArt.svelte';
  import Sheet from '../ui/Sheet.svelte';

  const KIND = { paquets: 'Paquets', dore: 'Paquet doré', wikiki: 'Wikiki', dos: 'Dos de carte', carte: 'Carte exclusive', skin: 'Skin de carte', cadre: 'Cadre de photo',
    vitrine: 'Vitrine', fond: 'Fond de vitrine', legende: 'Paquet légendaire', mythique: 'Paquet mythique', roue: 'Roue de Noël', chromatique: 'Paquet chromatique',
    epique: 'Paquets épiques', exceptionnel: 'Paquets exceptionnels', megavitrine: 'Profil' };
  const SITE = 'https://wiki-pick.com/season-pass';
  const d = $derived(season.d);
  const tone = (r) => (r === 'C' ? 'var(--ivory-2)' : color(r));
  let sel = $state(null), rules = $state(false), track = $state(null);

  loadSeason(true);
  const next = (x) => x.required > d.me.level;
  const first = $derived(d && (d.levels.find((x) => levelState(d, x) === 'ready') || d.levels.find((x) => next(x) && (x.free || d.me.subscriber)) || d.levels.find(next) || d.levels[0]));
  const groups = $derived(!d ? [] : d.levels.some((x) => x.line === 'free')
    ? [['Ligne gratuite', d.levels.filter((x) => x.line === 'free')], ['Ligne WIKI-PRO', d.levels.filter((x) => x.line !== 'free')]] : [['', d.levels]]);
  const levelName = (x) => (x.bonus ? 'Bonus' : x.endless ? 'Sans fin' : `Niveau ${x.required}`);
  const goal = (x) => (x.endless && d.me.level >= x.required - 1 && d.me.xp_next ? d.me.xp_next : x.xp);
  $effect(() => { if (d && sel == null && first) sel = first.level; });
  const item = $derived(d && d.levels.find((x) => x.level === sel));
  const st = $derived(d && item ? levelState(d, item) : '');
  const ready = $derived(d ? d.levels.filter((x) => levelState(d, x) === 'ready').length : 0);
  const pct = $derived(Math.round(levelProgress(d) * 100));
  const left = $derived(d ? d.season.left : 0);

  // la case choisie reste visible dans la grille des niveaux (sans faire défiler la page)
  $effect(() => {
    if (!track || sel == null) return;
    const el = track.querySelector(`[data-l="${sel}"]`);
    if (el && (el.offsetTop < track.scrollTop || el.offsetTop + el.offsetHeight > track.scrollTop + track.clientHeight)) track.scrollTop = el.offsetTop - track.clientHeight / 2 + el.offsetHeight / 2;
  });

  const take = () => run(() => call('season_take', item.level), (r) => {
    season.d = r.state.levels.length ? r.state : season.d;
    if (r.me) app.me = { ...app.me, ...r.me };
    collectionChanged();
    if (r.kind === 'roue') season.spins++;
    if (r.cards.length) ui.haul = { title: r.mythic ? 'Ton paquet mythique' : 'Ton paquet légendaire', hint: `${plural(r.cards.length, 'carte')}, dont une ${r.mythic ? 'mythique' : 'légendaire'} garantie.`, cards: r.cards };
    else if (r.merge) toast(`Tu avais déjà ${r.merge.from} : ${r.merge.to} rejoint ta collection.`, 'good', 7000);
    else if (r.stored) toast(`${r.title} : ajouté à tes paquets.`, 'good');
    else toast(`${r.title} : c'est à toi !`, 'good');
    if (r.badge) toast("Un insigne de saison est maintenant à côté de ton pseudo.", 'good');
  });
  const equip = (kind) => run(() => call('season_equip', kind, `${d.season.key}-${item.key}`), () => toast(kind === 'dos' ? 'Ce dos est maintenant sur tes cartes.' : 'Ce cadre est maintenant autour de ta photo.', 'good'));
  const when = (s) => { const j = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600); return j ? `${j} j ${h} h` : h ? `${h} h` : 'moins d’une heure'; };
</script>

<header class="ph">
  <h2>Season Pass</h2>
  {#if d && !d.season.future}<span class="count">niveau {d.me.level}</span>{/if}
  <span class="sp"></span>
  {#if ready}<button class="btn small gold readyb" onclick={() => (sel = first.level)}>{plural(ready, 'récompense')} à récupérer</button>{/if}
  {#if d && !d.season.future}<button class="icon-btn" aria-label="Comment gagner de l'XP" onclick={() => (rules = true)}><Icon name="help" /></button>{/if}
</header>
<div class="pb season">
{#if season.error && !d}
  <Empty title="Le Season Pass ne répond pas" text={season.error} />
  <button class="btn block" style="margin-top:14px" onclick={() => loadSeason(true)}>Réessayer</button>
{:else if !d}
  <div class="skeleton sk"></div>
{:else if d.season.future}
  <Empty title={d.season.name || 'Season Pass'} text={`La saison commence dans ${when(d.season.in)}.`} />
{:else}
  <div class="prog">
      <div class="trk"><i style:width="{pct}%"></i></div>
      <div class="meta num"><span>{d.me.xp_next ? `${fmt(d.me.xp)} / ${fmt(d.me.xp_next)} XP` : `${fmt(d.me.xp)} XP · niveau maximum`}</span><span>{d.season.open ? `se termine dans ${when(left)}` : 'terminée'}</span></div>
    </div>
  {#if !d.me.subscriber}<p class="note">{groups.length > 1 ? 'La ligne gratuite est pour tout le monde · la ligne WIKI-PRO pour les abonnés' : `${d.levels.filter((x) => x.free).length} récompenses gratuites · les autres avec WIKI-PRO`}</p>{/if}

  {#if item}
    <section class="stage" style:--rc={tone(item.rarity)} class:reserved={st === 'reserved'}>
      <div class="rays" aria-hidden="true"></div>
      <div class="obj" class:tall={item.kind === 'carte' && item.card}><RewardArt {item} big /></div>
      <div class="txt">
        <p class="kind">{KIND[item.kind] || ''} · {levelName(item)}{item.line === 'free' ? ' · gratuit' : item.line === 'pro' ? ' · WIKI-PRO' : ''}</p>
        <h2 class="serif">{item.title}</h2>
        {#if item.text}<p class="desc">{item.text}</p>{/if}
        <div class="act">
          {#if st === 'ready'}
            <ConfirmButton variant="primary" block label={item.endless ? `Récupérer ${plural(endlessLeft(d, item) * item.n, 'paquet')}` : item.kind === 'legende' || item.kind === 'mythique' ? 'Récupérer et ouvrir' : 'Récupérer'} onconfirm={take} />
          {:else if st === 'taken'}
            <span class="done"><Icon name="check" /> Récupérée</span>
            {#if item.kind === 'dos'}<button class="btn small" onclick={() => equip('dos')}>Utiliser ce dos</button>{/if}
            {#if item.kind === 'cadre'}<button class="btn small" onclick={() => equip('cadre')}>Mettre sur ma photo</button>{/if}
            {#if ['skin', 'vitrine', 'fond', 'megavitrine'].includes(item.kind)}<a class="btn small" href="https://wiki-pick.com/" target="_blank" rel="noopener noreferrer"><Icon name="out" />Sur wiki-pick.com</a>{/if}
          {:else if st === 'reserved'}
            <span class="lockl"><Icon name="lock" /> Réservée aux abonnés WIKI-PRO</span>
            <a class="btn small" href={SITE} target="_blank" rel="noopener noreferrer"><Icon name="out" />Voir sur le site</a>
          {:else if st === 'soon'}
            <span class="lockl">Niveau atteint · la carte arrive bientôt</span>
          {:else}
            <span class="lockl"><Icon name="lock" /> Encore {fmt(Math.max(0, goal(item) - d.me.xp))} XP</span>
          {/if}
        </div>
      </div>
    </section>
  {/if}

  <div class="band" bind:this={track}>
    {#each groups as [title, list] (title)}
    {#if title}<h3 class="line">{title}</h3>{/if}
    {#each list as x (x.level)}
      {@const st = levelState(d, x)}
      <button class="cell {st}" class:on={x.level === sel} data-l={x.level} style:--rc={tone(x.rarity)} onclick={() => (sel = x.level)}
        title={`${levelName(x)} : ${x.title}`}>
        <span class="n num">{x.bonus ? '★' : x.endless ? '∞' : x.required}</span>
        <span class="mini"><RewardArt item={x} /></span>
        <span class="st">{#if st === 'taken'}<Icon name="check" />{:else if st === 'ready'}<i class="dot"></i>{:else if st === 'reserved'}<Icon name="lock" />{:else if st === 'locked'}<Icon name="clock" />{/if}</span>
      </button>
    {/each}
    {/each}
  </div>

  <Sheet open={rules} onclose={() => (rules = false)} title="Comment gagner de l'XP">
    <ul class="rules">
      <li><span>Ouvrir un paquet</span><b class="num">+{d.rules.pack}</b></li>
      <li><span>Ouvrir un paquet doré</span><b class="num">+{d.rules.gold_pack}</b></li>
      <li><span>Tes {d.rules.market_first} premiers achats aux enchères du jour</span><b class="num">+{d.rules.bid}</b></li>
      <li><span>Tes {d.rules.market_first} premières ventes du jour</span><b class="num">+{d.rules.sale}</b></li>
      <li><span>Achats et ventes suivants</span><b class="num">+{d.rules.bid_after}</b></li>
      <li><span>Réussir un défi WBC</span><b class="num">+{d.rules.wbc}</b></li>
      {#if d.rules.active_xp}<li><span>Rester actif (un vrai geste toutes les {d.rules.active_every} min)</span><b class="num">+{d.rules.active_xp} / {d.rules.active_every} min</b></li>{/if}
      <li class="sub">Chaque carte trouvée dans un paquet</li>
      {#each Object.entries(d.rules.cards) as [r, xp]}<li><span style:color={color(r)}>{app.names[r] || r}</span><b class="num">+{xp}</b></li>{/each}
      {#if d.rules.shiny}<li><span>Chromatique</span><b class="num">+{d.rules.shiny}</b></li>{/if}
    </ul>
    <p class="muted fine">{d.me.active_minutes ? `Aujourd'hui : ${d.me.active_minutes} min comptées sur ${d.rules.active_max}. ` : ''}Le temps passé rapporte de l'XP seulement si tu joues vraiment : le signal part quand tu touches l'écran, au plus toutes les {d.rules.active_every} minutes, et le jeu décide.</p>
  </Sheet>
{/if}
</div>

<style>
  .season { display: flex; flex-direction: column; gap: 8px; }
  .sk { height: 320px; }
  .prog { display: grid; gap: 5px; }
  .trk { height: 6px; overflow: hidden; background: var(--ink-3); border-radius: 4px; }
  .trk i { display: block; height: 100%; border-radius: 4px; background: var(--ivory); transition: width .6s var(--ease); }
  .meta { display: flex; justify-content: space-between; gap: 10px; font-size: 12px; color: var(--muted); flex-wrap: wrap; }
  .note { font-size: 12px; color: var(--muted); }

  .stage { display: grid; grid-template-columns: 110px minmax(0, 1fr); align-items: center; gap: 12px; padding: 10px 12px; border-radius: var(--rad-m);
    background: color-mix(in srgb, var(--rc) 10%, var(--ink-2)); border: 1px solid color-mix(in srgb, var(--rc) 45%, transparent); }
  .rays { display: none; }
  .obj { display: grid; place-items: center; height: 132px; --s: 1; }
  .obj :global(.art.big) { --s: 2.4; } .obj :global(.art.big .cardw) { width: min(100%, 94px); }
  .txt { display: grid; gap: 4px; justify-items: start; min-width: 0; }
  .kind { font: 600 12px var(--sans); color: var(--rc); }
  .stage h2 { font: 600 19px/1.15 var(--serif); overflow-wrap: anywhere; }
  .desc { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; font-size: 13px; color: var(--muted); }
  .act { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 4px; }
  .done { display: inline-flex; align-items: center; gap: 6px; font-weight: 600; color: var(--good); }
  .lockl { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; color: var(--muted); }
  .stage.reserved .obj { filter: saturate(.6); }

  .band { position: relative; flex: 1 1 auto; display: grid; grid-template-columns: repeat(auto-fill, minmax(56px, 1fr)); grid-auto-rows: max-content; align-content: start; gap: 6px; max-height: 260px; overflow-y: auto; padding: 2px; }
  .line { grid-column: 1 / -1; align-self: end; font: 600 12px var(--sans); color: var(--muted); padding-top: 4px; }
  .cell { height: 78px; display: grid; grid-template-rows: auto 1fr auto; justify-items: center; gap: 2px; min-width: 0; padding: 4px 3px; cursor: pointer; color: var(--muted);
    background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); }
  .cell .n { font: 600 11px var(--sans); } .cell .mini { width: 100%; min-height: 0; overflow: hidden; display: grid; place-items: center; }
  .cell .st { height: 12px; display: grid; place-items: center; font-size: 11px; }
  .cell.taken { opacity: .55; } .cell.taken .st { color: var(--good); }
  .cell.ready { color: var(--text); border-color: var(--gold); }
  .cell.ready .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--gold); }
  .cell.reserved .mini { filter: grayscale(.8) brightness(.8); }
  .cell.locked .mini { opacity: .7; }
  .cell.on { color: var(--text); border-color: var(--rc); background: color-mix(in srgb, var(--rc) 22%, var(--ink-2)); box-shadow: 0 0 0 1px var(--rc); }

  .rules { display: grid; margin: 0 0 12px; padding: 0; list-style: none; }
  .rules li { display: flex; justify-content: space-between; gap: 14px; padding: 7px 0; border-bottom: 1px solid var(--line); }
  .rules li.sub { color: var(--muted); font-size: 13px; border-bottom: 0; padding-bottom: 2px; padding-top: 14px; }
  .rules b { color: var(--ivory); white-space: nowrap; }
  @media (min-width: 1000px) { .band { max-height: none; min-height: 90px; } }
  @media (min-width: 1000px) and (min-height: 820px) { .stage { grid-template-columns: 150px minmax(0, 1fr); } .obj { height: 190px; } .obj :global(.art.big) { --s: 3.2; } .obj :global(.art.big .cardw) { width: min(100%, 136px); } }
</style>
