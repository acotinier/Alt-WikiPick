// Routeur minimal par hash : #/page/paramètre. Aucune dépendance.
export const route = $state({ path: '/packs', parts: ['packs'] });

function parse() {
  let h = decodeURIComponent((location.hash || '').replace(/^#/, '')) || '/packs';
  if (!h.startsWith('/')) h = '/' + h;
  route.path = h.split('?')[0];
  route.parts = route.path.split('/').filter(Boolean);
}

export function startRouter() {
  parse();
  addEventListener('hashchange', parse);
}

export const go = (path, replace = false) => {
  const target = '#' + path.split('/').map((p, i) => (i ? encodeURIComponent(p) : p)).join('/');
  if (replace) history.replaceState(null, '', target), parse();
  else location.hash = target;
};

// Six pages, sans sous-onglets : chacune montre tout son sujet d'un coup. Raccourcis clavier 1 à 6.
export const SECTIONS = [
  { id: 'packs', label: 'Paquets', icon: 'pack' },
  { id: 'collection', label: 'Collection', icon: 'cards' },
  { id: 'market', label: 'Marché', icon: 'gavel' },
  { id: 'social', label: 'Social', icon: 'users' },
  { id: 'progress', label: 'Récompenses', short: 'Bonus', icon: 'gift' }, // `short` : barre du bas, sur téléphone
  { id: 'me', label: 'Profil', icon: 'user' },
];
