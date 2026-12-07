<script>
  // Les paquets sur un seul écran : à gauche le paquet et ses réglages, à droite la table où chaque paquet se pose dès que le site
  // a répondu. Le nombre est choisi par le joueur ; quand le site demande sa vérification, on pose SA question et on transmet SON clic.
  import { call } from '../lib/api.js';
  import { ago, clock, color, fmt, plural, rarityRank } from '../lib/format.js';
  import { app, collectionChanged, openCard, toast } from '../lib/store.svelte.js';
  import { go } from '../lib/router.svelte.js';
  import { clearTable, lay, pk, setMe, startPacks, stopPacks, table } from '../lib/packs.svelte.js';
  import { tick } from '../lib/ticker.svelte.js';
  import Card from '../ui/Card.svelte';
  import Challenge from '../ui/Challenge.svelte';
  import ConfirmButton from '../ui/ConfirmButton.svelte';
  import RarityFx from '../ui/RarityFx.svelte';
  import Sheet from '../ui/Sheet.svelte';

  const me = $derived(app.me || {});
  // ce qu'un lot peut ouvrir : la réserve et les paquets achetés ou offerts, jamais les spéciaux (ils se choisissent un par un)
  const n = $derived(me.reserve != null ? me.reserve + me.stock : me.packs ?? 0);
  const specials = $derived(Object.entries(me.speciaux || {}));
  const SPECIAL = { exceptionnel: '5 exceptionnelles', epique: '5 épiques', legende: 'Légendaire garantie', mythique: 'Mythique garantie', chromatique: 'Chromatique garantie',
    chance: 'Porte-Bonheur, chances ×2', gta: 'Spécial GTA VI', or_legende: 'Doré, légendaire garantie', or_mythique: 'Doré, mythique garantie', or_chromatique: 'Doré, chromatique garantie' };
  let many = $state(null); // null = le maximum disponible (par défaut)
  const maxK = $derived(Math.min(n, 1000)); // tout ce que tu as (même garde-fou que le serveur)
  const k = $derived(Math.max(1, Math.min(many ?? maxK, maxK)));
  const gold = $derived(!!(me.proPack || me.paquetOr));
  const left = $derived(me.next != null ? Math.max(0, Math.ceil(me.next - (tick.now - app.meAt) / 1000)) : null);
  const full = $derived((me.packReserve ?? me.packs ?? 0) >= (me.packMax ?? Infinity));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

  let ask = $state(null), history = $state([]), opening = $state(false), tableEl = $state(null), shown = $state(30);
  $effect(() => { if (!pk.running) call('pack_history').then((r) => { if (r.ok) history = r.packs; }); }); // relu à la fin de chaque lot

  // ---- la vérification du site : sa question, la réponse du joueur ----
  async function challenge() { // -> { defi, rep } ou null si le joueur renonce
    const r = await call('pack_challenge');
    if (!r.ok) { if (!r.expired) toast(r.error || 'Vérification indisponible pour le moment.', 'error'); return null; }
    return new Promise((resolve) => { ask = { q: r.challenge, resolve }; });
  }
  const answer = (rep) => { const a = ask; ask = null; a.resolve({ defi: a.q.id, rep }); };
  const other = async () => { const a = ask; ask = null; a.resolve(await challenge()); };
  const cancel = () => { const a = ask; ask = null; a.resolve(null); };

  async function open(count) {
    if (opening || pk.running || n < 1) return;
    opening = true;
    try {
      let proof = null;
      if (me.defi && !(proof = await challenge())) return;
      shown = 30;
      if ((await startPacks(count, proof)) === 'challenge') {
        if ((proof = await challenge())) await startPacks(count, proof);
      }
      many = null;
      if (innerWidth < 1000 && (pk.running || table.rows.length)) tableEl?.scrollIntoView({ block: 'start', behavior: reduced ? 'auto' : 'smooth' });
    } finally {
      opening = false;
    }
  }

  async function openGold() {
    if (opening || pk.running || !gold) return;
    opening = true;
    const r = await call('open_gold_pack');
    opening = false;
    if (!r.ok) return r.expired ? undefined : toast(r.error || 'Ouverture impossible', 'error');
    setMe(r.me);
    lay([...r.cards].sort((a, b) => rarityRank(b.rarity) - rarityRank(a.rarity)), { gold: true });
    call('pack_seen');
    collectionChanged();
  }

  // un paquet spécial, choisi par le joueur : un clic confirmé, un paquet
  async function openSpecial(type) {
    if (opening || pk.running) return;
    opening = true;
    try {
      const golden = type.startsWith('or_');
      let r;
      if (golden) r = await call('open_gold_pack', type);
      else {
        let proof = null;
        if (me.defi && !(proof = await challenge())) return;
        r = await call('open_pack', proof?.defi ?? null, proof?.rep ?? null, type);
        if (r.challenge && !proof) {
          if (!(proof = await challenge())) return;
          r = await call('open_pack', proof.defi, proof.rep, type);
        }
      }
      if (!r.ok) { if (!r.expired) toast(r.error || 'Ouverture impossible', 'error'); return; }
      setMe(r.me);
      lay([...r.cards].sort((a, b) => rarityRank(b.rarity) - rarityRank(a.rarity)), { gold: golden, special: SPECIAL[type], ticket: !!r.ticket });
      call('pack_seen');
      collectionChanged();
    } finally {
      opening = false;
    }
  }

  // ---- la mise en scène : une belle carte (Épique et plus) qui arrive, d'autant plus folle que la rareté est haute ----
  const GALA = ['SR', 'UR', 'L', 'M'];
  const FX_MS = { SR: 1700, UR: 2700, L: 4500, M: 7500 };
  const BUZZ = { SR: [30], UR: [40, 40, 80], L: [60, 50, 60, 200], M: [30, 40, 30, 40, 40, 40, 60, 40, 80, 40, 400, 80, 120] };
  let fx = $state(null), shake = $state(''), fxN = 0, fxTimer;
  function celebrate(c) {
    if (reduced || !GALA.includes(c.rarity)) return;
    if (fx && rarityRank(fx.r) < rarityRank(c.rarity)) return; // une mise en scène plus haute est en cours : on la laisse finir
    fx = { r: c.rarity, n: ++fxN, title: app.names[c.rarity] || c.rarity, card: c };
    clearTimeout(fxTimer);
    fxTimer = setTimeout(() => (fx = null), FX_MS[c.rarity]);
    if (c.rarity === 'L' || c.rarity === 'M') { shake = c.rarity; setTimeout(() => (shake = ''), c.rarity === 'M' ? 3300 : 1900); }
    try { navigator.vibrate && navigator.vibrate(BUZZ[c.rarity]); } catch { /* pas de vibreur : tant pis */ }
  }
  const best = (cards) => cards.reduce((b, c) => (!b || rarityRank(c.rarity) < rarityRank(b.rarity) ? c : b), null);
  let lastKey = table.rows[0]?.key ?? 0; // revenir sur la page ne rejoue rien
  $effect(() => {
    const top = table.rows[0];
    if (!top || top.key <= lastKey) return;
    const fresh = table.rows.filter((r) => r.key > lastKey);
    lastKey = top.key;
    const c = best(fresh.flatMap((r) => r.cards));
    if (c) setTimeout(() => celebrate(c), reduced ? 0 : 450);
  });
  $effect(() => () => clearTimeout(fxTimer));

  // ---- démonstration : un tirage FICTIF (aucun appel au jeu, rien ne change dans ta collection) ----
  const DEMO = [["Lune", "satellite naturel de la Terre", "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e1/FullMoon2010.jpg/330px-FullMoon2010.jpg"], ["Mont Blanc", "plus haut sommet des Alpes", "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d0/Mont_Blanc_oct_2005.jpg/330px-Mont_Blanc_oct_2005.jpg"], ["Lion", "espèce de mammifères carnivores", "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/73/Lion_waiting_in_Namibia.jpg/330px-Lion_waiting_in_Namibia.jpg"], ["La Grande Vague de Kanagawa", "estampe de Hokusai, 1830", "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a5/Tsunami_by_hokusai_19th_century.jpg/330px-Tsunami_by_hokusai_19th_century.jpg"], ["Tour Eiffel", "tour de fer puddlé de 330 mètres à Paris", "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a8/Tour_Eiffel_Wikimedia_Commons.jpg/330px-Tour_Eiffel_Wikimedia_Commons.jpg"]];
  const DEMO_RARITIES = ['C', 'PC', 'R', 'SR', 'UR', 'L', 'M'];
  let demoPick = $state(false);
  function startDemo(r) {
    const lower = ['C', 'C', 'PC', 'R', 'SR'].filter((x) => rarityRank(x) > rarityRank(r)).slice(0, 4);
    while (lower.length < 4) lower.unshift('C');
    demoPick = false;
    lay([...lower, r].map((rar, i) => ({ cid: 'demo:' + i, name: DEMO[i][0], desc: DEMO[i][1], img: DEMO[i][2], rarity: rar, reads: 9000 + i * 4300000, shiny: false, copies: 1, locked: false, tags: [], ids: [], new: i % 2 === 1 })), { demo: true });
  }

  // ---- ce qu'il y a sur la table ----
  const rows = $derived(table.rows.length ? table.rows : history.slice(0, 12).map((p, i) => ({ key: -i - 1, ts: p.ts, cards: p.cards, gold: p.gold, old: true })));
  const real = $derived(table.rows.filter((r) => !r.demo));
  const drawn = $derived(real.flatMap((r) => r.cards));
  const tickets = $derived(real.filter((r) => r.ticket).length); // tours de roue offerts par le jeu à l'ouverture
  const top = $derived(best(drawn));
  const title = (r) => (r.demo ? 'Démonstration : tirage fictif' : r.special ? `Paquet spécial : ${r.special}` : r.old ? ago(r.ts) : r.gold ? 'Paquet doré' : r.of > 1 ? `Paquet ${r.number} sur ${r.of}` : 'Paquet ouvert');
  const sorted = (cards) => [...cards].sort((a, b) => rarityRank(b.rarity) - rarityRank(a.rarity) || Number(a.shiny) - Number(b.shiny)); // la meilleure à droite

  // ta chance mesurée : paquets contenant au moins une carte de la rareté, contre les chances annoncées par le site
  const luck = $derived.by(() => {
    const odds = app.info.odds || {}, base = history.filter((p) => !p.gold), nb = base.length, out = []; // les paquets dorés ont d'autres chances
    for (const r of ['M', 'L', 'UR', 'SR', 'R']) {
      if (odds[r] == null || odds[r] >= 50) continue;
      out.push([r, app.names[r] || r, base.filter((p) => p.cards.some((c) => c.rarity === r)).length, (nb * odds[r]) / 100]);
    }
    return { nb, rows: out };
  });
  const dec = (x) => (x > 0 && x < 0.1 ? '< 0,1' : x.toLocaleString('fr-FR', { maximumFractionDigits: 1 }));
</script>

<div class="board packs">
  <section class="panel side">
    <div class="pb ctl">
      <div class="pack-wrap" class:empty={n < 1} class:tearing={pk.running || opening} data-n={Math.min(n, 3)} aria-hidden="true">
        <div class="pk under u2"><div class="art"></div></div><div class="pk under u1"><div class="art"></div></div>
        <div class="pk main"><div class="art"><span class="logo serif">Wiki<span>·</span>Pick</span><span class="sub">5 articles au hasard</span></div></div>
      </div>
      <h2 class="reserve serif">{n < 1 ? 'Aucun paquet en réserve' : plural(n, 'paquet') + ' en réserve'}</h2>
      <p class="next muted num">{left == null ? '' : full ? 'Réserve pleine' : `Prochain paquet dans ${clock(left)}`}{me.stock ? `, dont ${plural(me.stock, 'paquet')} achetés ou offerts` : ''}</p>

      {#if pk.running}
        <div class="run" aria-live="polite">
          <div class="meter"><i style:width="{pk.wanted ? (pk.done / pk.wanted) * 100 : 0}%"></i></div>
          <p class="num">{pk.done} sur {plural(pk.wanted, 'paquet')} ouverts</p>
          <button class="btn block stop" onclick={stopPacks}>Arrêter</button>
        </div>
      {:else}
        {#if n > 1}
          <div class="many">
            <div class="mhead"><span>Paquets à ouvrir</span>
              <div class="stepper"><button aria-label="Moins" disabled={k <= 1} onclick={() => (many = k - 1)}>−</button><input class="num" type="number" inputmode="numeric" min="1" max={maxK} value={k} aria-label="Paquets à ouvrir" onchange={(e) => { many = Math.max(1, Math.min(Math.floor(+e.currentTarget.value) || 1, maxK)); e.currentTarget.value = many; }} /><button aria-label="Plus" disabled={k >= maxK} onclick={() => (many = k + 1)}>+</button></div></div>
            <input class="range" type="range" min="1" max={maxK} step="1" value={k} aria-label="Nombre de paquets" oninput={(e) => (many = +e.currentTarget.value)} />
          </div>
        {/if}
        <!-- au-delà de 20, un second clic : le lot est long -->
        <ConfirmButton variant="primary big openb" block disabled={opening || n < 1} label={opening ? 'Ouverture…' : k > 1 ? `Ouvrir ${k} paquets` : 'Ouvrir un paquet'}
          confirm={k > 20 ? `Confirmer : ouvrir ${k} paquets` : null} onconfirm={() => open(k)} />
        {#if gold}<button class="btn gold big block goldb" disabled={opening} onclick={openGold}>{me.proPack ? 'Paquet PRO du jour' : 'Ton paquet doré offert'}, {plural(me.proCards || 20, 'carte')}</button>{/if}
      {/if}
      {#if pk.note}
        <p class="note" role="status">{pk.note}</p>
        {#if pk.resume > 0 && n > 0}<button class="btn block resume" onclick={() => open(Math.min(pk.resume, n))}>Répondre et ouvrir {plural(Math.min(pk.resume, n), 'paquet')}</button>{/if}
      {/if}
      {#if tickets}<button class="btn gold block wheelb" onclick={() => go('/progress')}>{plural(tickets, 'tour de roue offert', 'tours de roue offerts')} : voir la roue</button>{/if}
      {#if specials.length && !pk.running}
        <div class="specials">
          <h3 class="sec">Paquets spéciaux</h3>
          {#each specials as [type, nb] (type)}
            <ConfirmButton small block variant="gold special" label={`${SPECIAL[type] || type} (${nb})`} confirm="Confirmer : ouvrir ce paquet" disabled={opening} onconfirm={() => openSpecial(type)} />
          {/each}
        </div>
      {/if}
      <button class="btn small ghost demo" disabled={pk.running} onclick={() => (demoPick = true)}>Voir les animations</button>

      {#if luck.nb && luck.rows.length}
        <div class="luck">
          <h3 class="sec">Ta chance sur {plural(luck.nb, 'paquet')}</h3>
          {#each luck.rows as [r, name, got, exp]}<div class="lk" style:--c={color(r)}><span>{name}</span><b class="num">{got}</b><small class="muted num">attendu {dec(exp)}</small></div>{/each}
          {#if luck.nb < 10}<p class="muted fine">La comparaison devient parlante à partir d'une dizaine de paquets.</p>{/if}
        </div>
      {/if}
    </div>
  </section>

  <section class="panel tbl" class:fx-shake-l={shake === 'L'} class:fx-shake-m={shake === 'M'} bind:this={tableEl}>
    <header class="ph">
      <h2>{table.rows.length ? 'Sur la table' : 'Tes derniers paquets'}</h2>
      {#if drawn.length}<span class="count summary">{plural(real.length, 'paquet')}, {plural(drawn.length, 'carte')}, dont {plural(drawn.filter((c) => c.new).length, 'nouvelle')}.{#if top}{' '}La plus rare : <b style:color={color(top.rarity)}>{top.name}</b>{/if}</span>{/if}
      <span class="sp"></span>
      {#if pk.running}<button class="btn small halt" onclick={stopPacks}>Arrêter ({pk.done} / {pk.wanted})</button>{/if}
      {#if table.rows.length}<button class="btn small ghost clear" disabled={pk.running} onclick={clearTable}>Vider la table</button>{/if}
    </header>
    <div class="pb">
      {#each rows.slice(0, shown) as row (row.key)}
        <article class="pack" class:old={row.old} class:demo={row.demo}>
          <h3>{title(row)}{#if row.ticket}<span class="pill gold ticket">Tour de roue offert</span>{/if}</h3>
          <div class="cards" class:many={row.cards.length > 6}>
            {#each sorted(row.cards) as c, i (c.cid + i)}
              <div class="slot" style:--i={row.old ? 0 : Math.min(i, 9)} data-rv={!row.old && GALA.includes(c.rarity) ? c.rarity : null} style:--c={color(c.rarity)}>
                <Card card={c} width={250} onclick={() => openCard(c)}>{#if c.new}<span class="new">Nouvelle</span>{/if}</Card>
              </div>
            {/each}
          </div>
        </article>
      {:else}
        <div class="void">
          <p class="serif">La table est vide.</p>
          <p class="muted">Ouvre un paquet : ses cartes se posent ici dès que le site répond, un paquet après l'autre.</p>
        </div>
      {/each}
      {#if rows.length > shown}<button class="btn block more" onclick={() => (shown += 60)}>Voir les paquets précédents ({rows.length - shown})</button>{/if}
    </div>
  </section>
</div>

<Sheet open={demoPick} onclose={() => (demoPick = false)} title="Voir les animations">
  <p class="muted">Un tirage fictif : la carte de la rareté choisie arrive en dernier. Ça ne consomme aucun paquet et ne touche pas à ta collection.</p>
  <div class="dpick">{#each DEMO_RARITIES as r}<button class="dchip" style:--c={color(r)} onclick={() => startDemo(r)}>{app.names[r] || r}</button>{/each}</div>
</Sheet>

{#if fx}{#key fx.n}<RarityFx r={fx.r} title={fx.title} card={fx.card} />{/key}{/if}

<Sheet open={!!ask} onclose={cancel} title="Avant d'ouvrir tes paquets">
  {#if ask}<Challenge challenge={ask.q} onanswer={answer} onother={other} oncancel={cancel} />{/if}
</Sheet>

<style>
  .ctl { display: grid; justify-items: center; align-content: start; gap: 8px; text-align: center; }
  .reserve { font-size: 22px; } .next { min-height: 20px; }
  .many, .run { display: grid; gap: 6px; width: 100%; max-width: 340px; }
  .ctl :global(.openb), .goldb, .wheelb, .resume, .note, .luck, .specials { max-width: 340px; }
  .specials { display: grid; gap: 6px; width: 100%; text-align: left; }
  .goldb { white-space: normal; padding-block: 8px; line-height: 1.25; }
  .mhead { display: flex; align-items: center; justify-content: space-between; gap: 12px; color: var(--muted); font-size: 13.5px; }
  .stepper { display: flex; align-items: center; gap: 2px; background: var(--ink-2); border: 1px solid var(--line); border-radius: var(--rad-m); }
  .stepper button { width: 34px; height: 34px; font: 600 19px var(--sans); background: none; border: 0; cursor: pointer; } .stepper button:disabled { opacity: .3; cursor: default; }
  .stepper input { width: 4.2ch; min-width: 40px; padding: 0; text-align: center; font: 600 19px var(--serif); color: var(--ivory); background: none; border: 0; appearance: textfield; }
  .stepper input::-webkit-inner-spin-button, .stepper input::-webkit-outer-spin-button { appearance: none; margin: 0; }
  .range { width: 100%; height: 22px; accent-color: var(--ivory); }
  .note { width: 100%; padding: 8px 10px; font-size: 13px; text-align: left; background: color-mix(in srgb, var(--warn) 9%, transparent); border: 1px solid color-mix(in srgb, var(--warn) 35%, transparent); border-radius: var(--rad-m); }
  .luck { width: 100%; text-align: left; margin-top: 6px; }
  .lk { display: grid; grid-template-columns: 1fr 34px 90px; align-items: center; gap: 8px; padding: 4px 0; border-bottom: 1px solid var(--line); font-size: 13px; }
  .lk span { display: inline-flex; align-items: center; gap: 8px; } .lk span::before { content: ""; width: 7px; height: 7px; transform: rotate(45deg); background: var(--c); }
  .lk b { text-align: right; } .lk small { text-align: right; font-size: 11.5px; }

  .pack-wrap { position: relative; width: clamp(96px, 17dvh, 150px); aspect-ratio: 5 / 8; margin: 8px 0 16px; }
  .pk { position: absolute; inset: 0; filter: drop-shadow(0 16px 18px rgba(0, 0, 0, .45)); }
  .pk.under { filter: brightness(.65); }
  .u1 { transform: translate(12px, 6px) rotate(5deg); } .u2 { transform: translate(-13px, 9px) rotate(-6deg); }
  .pack-wrap[data-n="0"] .under, .pack-wrap[data-n="1"] .under, .pack-wrap[data-n="2"] .u2 { display: none; }
  .pack-wrap.empty .main { filter: grayscale(.8) brightness(.5); }
  .pack-wrap.tearing .main { animation: shakepack .5s ease-in-out infinite; }
  @keyframes shakepack { 25% { transform: rotate(-3deg) translateY(-2px); } 75% { transform: rotate(3deg) translateY(1px); } }
  .art { position: absolute; inset: 0; border-radius: 8px; overflow: hidden; background:
    repeating-linear-gradient(90deg, rgba(255, 255, 255, .2) 0 2px, transparent 2px 6px) top / 100% 4% no-repeat, repeating-linear-gradient(90deg, rgba(255, 255, 255, .2) 0 2px, transparent 2px 6px) bottom / 100% 4% no-repeat,
    linear-gradient(165deg, #23408a 0%, #3a63c8 48%, #1d2f68 100%); }
  .art::after { content: ""; position: absolute; inset: 0; mix-blend-mode: color-dodge; opacity: .4; background: linear-gradient(115deg, transparent 14%, rgba(255, 90, 200, .4) 32%, rgba(90, 220, 255, .45) 50%, rgba(255, 235, 120, .4) 68%, transparent 86%); }
  .main .art::before { content: ""; position: absolute; inset: 14% 9%; border: 1px solid rgba(255, 255, 255, .3); border-radius: 5px; }
  .logo { position: absolute; left: 0; right: 0; top: 38%; font-size: 24px; font-weight: 700; color: #f7f8ff; }
  .logo span { color: var(--gold); }
  .sub { position: absolute; left: 0; right: 0; bottom: 20%; font: 500 10px var(--sans); color: rgba(255, 255, 255, .75); }

  .summary { min-width: 0; }
  .pack { padding-bottom: 14px; }
  .pack + .pack { padding-top: 10px; border-top: 1px solid var(--line); }
  .pack h3 { margin-bottom: 8px; font: 600 13px var(--sans); color: var(--muted); }
  .pack.demo h3 { color: var(--warn); }
  .ticket { margin-left: 8px; }
  .cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; max-width: 940px; perspective: 1200px; }
  .slot { position: relative; min-width: 0; animation: deal .45s var(--ease) backwards; animation-delay: calc(var(--i) * 70ms); }
  .old .slot { animation: none; }
  @keyframes deal { from { opacity: 0; transform: translateY(-14px) rotateY(90deg); } }
  .slot[data-rv="SR"] { animation: deal .45s var(--ease) backwards, rv .9s .5s ease-out; }
  .slot[data-rv="UR"], .slot[data-rv="L"], .slot[data-rv="M"] { animation: deal .45s var(--ease) backwards, rv 1.6s .5s ease-out; }
  @keyframes rv { 35% { transform: scale(1.07); filter: drop-shadow(0 0 20px var(--c)); } }
  .new { position: absolute; top: 5px; left: 5px; z-index: 3; padding: 0 7px; font: 700 10px/16px var(--sans); color: var(--on-ivory); background: var(--ivory); border-radius: 99px; }
  .void { display: grid; place-content: center; gap: 6px; min-height: 240px; height: 100%; padding: 20px; text-align: center; } .void .serif { font-size: 22px; } .void .muted { max-width: 42ch; }
  .dpick { display: grid; gap: 8px; margin-top: 12px; }
  .dchip { display: flex; align-items: center; gap: 10px; min-height: 42px; padding: 0 14px; font: 600 16px var(--serif); text-align: left; cursor: pointer;
    background: color-mix(in srgb, var(--c) 14%, var(--ink-2)); border: 1px solid color-mix(in srgb, var(--c) 55%, transparent); border-radius: var(--rad-m); }
  .dchip::before { content: ""; width: 9px; height: 9px; transform: rotate(45deg); background: var(--c); }

  @media (min-width: 640px) { .cards { grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; } }
  @media (min-width: 1000px) { .packs { grid-template-columns: 320px minmax(0, 1fr); } .halt { display: none; } }
  @media (min-width: 1000px) and (max-height: 760px) { .pack-wrap { width: 84px; margin-bottom: 10px; } .logo { font-size: 15px; } .sub { display: none; } }
</style>
