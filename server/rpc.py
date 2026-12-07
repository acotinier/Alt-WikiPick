"""Ce que l'interface web a le droit d'appeler : les méthodes publiques de `Service`, une par une.

Règle : toute nouvelle méthode publique de `Service` doit être rangée ici, soit dans ALLOWED (appelable depuis le
navigateur), soit dans DENIED (réservée au serveur ou au bureau). `test_server.py` échoue sinon : on ne publie jamais
une méthode sans l'avoir décidé."""

ALLOWED = frozenset("""
load_me load_collection cache_get
open_pack open_gold_pack pack_challenge pack_history pack_seen
prefs_get prefs_set watch_get watch_set
load_notifications read_notifications load_market stream_watch_market load_card load_trades load_ranking
actions_get auction_get bid auction_create auction_cancel auction_price trade_action trade_send
recycle cards_lock cards_tag season_get season_take season_equip season_active news_get open_packs packs_start packs_job packs_stop tags_get tag_save tag_delete card_tags_set exclusive_hide hidden_get hidden_set fusion_get fusion_do fusion_start fusion_job fusion_stop corbeille_get corbeille_restore corbeille_empty card_lock card_for_sale wish_set
friends_get user_cards pro_market
combat_info combat_state combat_decks combat_deck_save combat_deck_delete combat_challenge combat_answer
combat_choice combat_team combat_cancel combat_chest users_search
conversations_get thread_get message_send friends_list players_search friend_action friend_favorite
profile_get player_cards guilds_get guild_get guild_chat_seen guild_action achievements_get claim
wheel_get wheel_spin goal_get goal_claim trophies_get trophy_take trophy_choose trophy_title trophy_favorite
style_get style_wear style_colors skin_set wishlist_get albums_get album_get album_create album_delete album_feature
album_order album_fill album_clear_page
""".split())

# Les méthodes qui modifient quelque chose : leur réponse est rejouée (jamais l'action) quand la même clé revient.
# Le suivi d'un lot : l'écran le demande plusieurs fois par seconde et rien ne part vers le jeu. Compté à part, il ne mange pas
# le quota des autres appels (et un lot ne s'arrête pas parce qu'on a regardé une autre page).
POLLS = frozenset(("packs_job", "fusion_job"))
POLLS_PER_MINUTE = 900

WRITES = frozenset("""
open_pack open_gold_pack open_packs packs_start pack_seen prefs_set watch_set read_notifications
bid auction_create auction_cancel auction_price trade_action trade_send recycle cards_lock cards_tag
season_take season_equip tag_save tag_delete card_tags_set exclusive_hide hidden_set fusion_do fusion_start
corbeille_restore corbeille_empty card_lock card_for_sale wish_set combat_deck_save combat_deck_delete
combat_challenge combat_answer combat_choice combat_team combat_cancel combat_chest message_send friend_action
friend_favorite guild_chat_seen guild_action claim
wheel_spin goal_claim trophy_take trophy_choose trophy_title trophy_favorite style_wear style_colors skin_set
album_create album_delete album_feature album_order album_fill album_clear_page
""".split())

DENIED = frozenset("""
start_stream stop_stream poll_events logout ensure_me export_collection
""".split())
# start/stop/poll : le serveur gère lui-même le flux (voir /api/events). logout : /api/auth/logout.
# export_collection écrit un fichier local : le web utilise /api/export.csv.
