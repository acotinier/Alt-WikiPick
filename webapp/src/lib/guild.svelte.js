// Ta guilde, partagée entre le tchat (au centre de la page Social) et son panneau : une lecture, les mêmes données aux deux endroits.
import { call } from './api.js';
import { app, run, toast } from './store.svelte.js';

export const gd = $state({ list: null, g: null, err: '' });
let seq = 0;

export async function loadGuild() {
  const mine = ++seq;
  const l = await call('guilds_get');
  if (mine !== seq) return;
  if (!l.ok) { gd.err = l.error || 'Guildes indisponibles'; return; }
  gd.err = ''; gd.list = l;
  if (!l.mine) { gd.g = null; return; }
  const r = await call('guild_get', l.mine);
  if (mine === seq) gd.g = r.ok ? r.guild : null;
}

export const guildAct = (action, arg, text, okMsg, after = loadGuild) =>
  run(() => call('guild_action', action, arg, text), (r) => { if (okMsg) toast(typeof okMsg === 'function' ? okMsg(r) : okMsg, 'good'); return after(r); });

// le tchat est à l'écran : on le marque vu, comme le site
export function seenGuildChat() {
  const gc = app.rewards && app.rewards.guild_chat;
  if (gc && gd.g && gd.g.id === gc.guild && gc.last > gc.seen) { gc.seen = gc.last; call('guild_chat_seen'); }
}
