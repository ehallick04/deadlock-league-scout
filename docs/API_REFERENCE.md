# Deadlock API reference

Generated 2026-12-13 by `api_reference.py` from https://api.deadlock-api.com/openapi.json (spec version 0.1.0) and one live match. Re-run it after an API change and read the diff. Docs site: <https://api.deadlock-api.com/docs>.

Read this instead of guessing field names: when a field here disagrees with the code, the code is the one to fix.

## Measured facts the spec doesn't say

- `/v1/matches/metadata` filters to `match_mode=ranked,unranked` unless told otherwise, even when `match_ids` are named. A custom game asked for by id comes back **404 No matches found** without `match_mode=private_lobby`.
- No players come back from `/v1/matches/metadata` unless `include_player_info=true`.
- A player's `player_match_outcome` can also be `Penalized`, `PenalizedParty` or `NotScored` (`3`, `4`, `5`; `0` is invalid): no result. Across 21,698 cached matches `team` was only ever `Team0`/`Team1` and `winning_team` agreed with every player's own result.
- The two match endpoints encode the same facts differently (table below). Both number the sides the same way, so a winner never needs shifting to line up with a side.
- A 404 from `/v1/matches/metadata` means no matches matched, not a bad request.
- `order_by` takes a bare column; `order_direction` is separate. `"match_id desc"` is a 400.
- In both rank endpoints `rank` is the **tier** and `badge` is the badge (`tier*10 + subrank`, subranks 1-6). Badge 0 is unranked. Read `badge`.
- Responses are cached upstream for 5 minutes (`cache-control: max-age=300`).
- The API sits behind Cloudflare, which blocks Python's default user agent; send a real one.

## Match metadata, as returned

The spec types both match endpoints as a bare `object`. This is what match `144923051` (a custom game) actually returns. Field names are what the API sends today; anything not listed here should be treated as absent.

### Same fact, two encodings

| Field | `/v1/matches/metadata` | `/v1/matches/{id}/metadata` (under `match_info`) |
|---|---|---|
| `winning_team` | `'Team1'` | `1` |
| `match_outcome` | `'TeamWin'` | `0` |
| `match_mode` | `'PrivateLobby'` | `2` |
| `game_mode` | `'Normal'` | `1` |
| `start_time` | `'2026-11-28 03:21:34'` (UTC) | `1795836094` (Unix seconds = 2026-11-28 03:21:34 UTC) |
| player `player_match_outcome` | `'Win'` | `1` |
| player `player_match_outcome` | `'Loss'` | `2` |
| player `team` | `'Team0'` | `0` |
| player `team` | `'Team1'` | `1` |

So: side `Team0` is `0` and `Team1` is `1` in both, and `winning_team` uses the same numbering as the players' `team`. A player's outcome is `Win`/`Loss` or `1`/`2`. `match_outcome` is not which side won (`TeamWin` = `0` here); read `winning_team`.

#### `/v1/matches/metadata` (include_info, include_player_info, include_player_items)

| Field | Type |
|---|---|
| `[].average_badge` | null |
| `[].average_badge_team0` | int |
| `[].average_badge_team1` | int |
| `[].banned_hero_ids` | array |
| `[].duration_s` | int |
| `[].game_mode` | string |
| `[].match_id` | int |
| `[].match_mode` | string |
| `[].match_outcome` | string |
| `[].not_scored` | bool |
| `[].players` | array |
| `[].players[].abandon_match_time_s` | int |
| `[].players[].ability_points` | int |
| `[].players[].accolades` | array |
| `[].players[].accolades[].accolade_id` | int |
| `[].players[].accolades[].accolade_stat_value` | int |
| `[].players[].accolades[].accolade_threshold_achieved` | int |
| `[].players[].account_id` | int |
| `[].players[].assigned_lane` | int |
| `[].players[].assists` | int |
| `[].players[].deaths` | int |
| `[].players[].denies` | int |
| `[].players[].hero_build_id` | int |
| `[].players[].hero_id` | int |
| `[].players[].hero_release_votes` | array |
| `[].players[].hero_xp_rewards` | array |
| `[].players[].hero_xp_rewards[].hero_id` | int |
| `[].players[].hero_xp_rewards[].reason` | string |
| `[].players[].hero_xp_rewards[].xp_grant` | int |
| `[].players[].items` | array |
| `[].players[].items[].flags` | int |
| `[].players[].items[].game_time_s` | int |
| `[].players[].items[].imbued_ability_id` | int |
| `[].players[].items[].item_id` | int |
| `[].players[].items[].net_worth_at_buy` | int |
| `[].players[].items[].sold_time_s` | int |
| `[].players[].items[].upgrade_id` | int |
| `[].players[].items[].upgrade_info` | int |
| `[].players[].kills` | int |
| `[].players[].last_hits` | int |
| `[].players[].mvp_rank` | int |
| `[].players[].net_worth` | int |
| `[].players[].player_level` | int |
| `[].players[].player_match_outcome` | string |
| `[].players[].player_slot` | int |
| `[].players[].power_up_buffs` | array |
| `[].players[].power_up_buffs[].is_permanent` | bool |
| `[].players[].power_up_buffs[].pickup_stat_values` | array |
| `[].players[].power_up_buffs[].pickup_stat_values[]` | float or int |
| `[].players[].power_up_buffs[].pickup_times_s` | array |
| `[].players[].power_up_buffs[].pickup_times_s[]` | int |
| `[].players[].power_up_buffs[].type` | string |
| `[].players[].power_up_buffs[].value` | int |
| `[].players[].pregame_hero_id` | int |
| `[].players[].team` | string |
| `[].start_time` | string |
| `[].winning_team` | string |

#### `/v1/matches/{id}/metadata` (big sub-trees left out)

| Field | Type |
|---|---|
| `banned_hero_ids` | array |
| `hero_build_ids.1002202558` | int |
| `hero_build_ids.131386009` | int |
| `hero_build_ids.139606453` | int |
| `hero_build_ids.150415844` | int |
| `hero_build_ids.158643634` | int |
| `hero_build_ids.1860115091` | int |
| `hero_build_ids.210593923` | int |
| `hero_build_ids.246129403` | int |
| `hero_build_ids.311965653` | int |
| `hero_build_ids.453827615` | int |
| `hero_build_ids.488237465` | int |
| `hero_build_ids.680493234` | int |
| `match_info.average_badge_team0` | int |
| `match_info.average_badge_team1` | int |
| `match_info.bot_difficulty` | int |
| `match_info.corrupted_penalty_seed` | int |
| `match_info.duration_s` | int |
| `match_info.game_mode` | int |
| `match_info.game_mode_version` | int |
| `match_info.is_high_skill_range_parties` | bool |
| `match_info.legacy_objectives_mask` | null |
| `match_info.low_pri_pool` | bool |
| `match_info.match_id` | int |
| `match_info.match_mode` | int |
| `match_info.match_outcome` | int |
| `match_info.new_player_pool` | bool |
| `match_info.not_scored` | bool |
| `match_info.objectives_mask_team0` | int |
| `match_info.objectives_mask_team1` | int |
| `match_info.players` | array |
| `match_info.players[].abandon_match_time_s` | int |
| `match_info.players[].ability_points` | int |
| `match_info.players[].account_id` | int |
| `match_info.players[].assigned_lane` | int |
| `match_info.players[].assists` | int |
| `match_info.players[].deaths` | int |
| `match_info.players[].denies` | int |
| `match_info.players[].earned_holiday_award_2025` | null |
| `match_info.players[].hero_id` | int |
| `match_info.players[].items` | array |
| `match_info.players[].items[].flags` | int |
| `match_info.players[].items[].game_time_s` | int |
| `match_info.players[].items[].imbued_ability_id` | int |
| `match_info.players[].items[].item_id` | int |
| `match_info.players[].items[].sold_time_s` | int |
| `match_info.players[].items[].upgrade_id` | int |
| `match_info.players[].items[].upgrade_info` | int |
| `match_info.players[].kills` | int |
| `match_info.players[].last_hits` | int |
| `match_info.players[].level` | int |
| `match_info.players[].mvp_rank` | int or null |
| `match_info.players[].net_worth` | int |
| `match_info.players[].player_match_outcome` | int |
| `match_info.players[].player_rank_data` | null |
| `match_info.players[].player_slot` | int |
| `match_info.players[].rewards_eligible` | bool |
| `match_info.players[].stats_type_stat` | array |
| `match_info.players[].stats_type_stat[]` | float |
| `match_info.players[].team` | int |
| `match_info.rank_interval` | int |
| `match_info.ranked_type` | int |
| `match_info.rewards_eligible` | bool |
| `match_info.start_time` | int |
| `match_info.street_brawl_rounds` | array |
| `match_info.watched_death_replays` | array |
| `match_info.winning_team` | int |
| `pregame_hero_ids.1002202558` | int |
| `pregame_hero_ids.131386009` | int |
| `pregame_hero_ids.139606453` | int |
| `pregame_hero_ids.150415844` | int |
| `pregame_hero_ids.158643634` | int |
| `pregame_hero_ids.1860115091` | int |
| `pregame_hero_ids.210593923` | int |
| `pregame_hero_ids.246129403` | int |
| `pregame_hero_ids.311965653` | int |
| `pregame_hero_ids.453827615` | int |
| `pregame_hero_ids.488237465` | int |
| `pregame_hero_ids.680493234` | int |

## Endpoints this project uses

### `GET /v1/matches/metadata`

Many matches at once: lineups, sides, winners, items. Used by `deadlock.bulk_match_metadata, server.metadata`.

This endpoints lets you fetch multiple match metadata at once.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `include_info` | query | boolean | `True` | Include match info in the response. |
| `include_more_info` | query | boolean |  | Include more match info in the response. |
| `include_objectives` | query | boolean |  | Include objectives in the response. |
| `include_mid_boss` | query | boolean |  | Include midboss in the response. |
| `include_player_info` | query | boolean |  | Include player info in the response. |
| `include_player_kda` | query | boolean |  | Include only K/D/A fields (`kills`, `deaths`, `assists`) for players. |
| `include_player_items` | query | boolean |  | Include player items in the response. |
| `include_player_stats` | query | boolean |  | Include player stats in the response. |
| `include_player_final_stats` | query | boolean |  | Include only the final per-player stats (last sample of every `stats.*` time-series) as a single `final_stats` object. |
| `include_player_death_details` | query | boolean |  | Include player death details in the response. |
| `include_player_damage_matrix` | query | boolean |  | Include each player's damage matrix as `damage_matrix`, and the match's `slot_hero_ids`. |
| `game_mode` | query | string or null |  | Comma-separated game modes. |
| `match_mode` | query | string or null |  | Filter matches based on the match mode. |
| `match_ids` | query | array of integer or null |  | Comma separated list of match ids, limited by `limit` |
| `min_unix_timestamp` | query | integer or null |  | Filter matches based on their start time (Unix timestamp). |
| `max_unix_timestamp` | query | integer or null |  | Filter matches based on their start time (Unix timestamp). |
| `min_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `max_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `min_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `max_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `min_match_id` | query | integer or null |  | Filter matches based on their ID. |
| `max_match_id` | query | integer or null |  | Filter matches based on their ID. |
| `is_high_skill_range_parties` | query | boolean or null |  | Filter matches based on whether they are in the high skill range. |
| `is_low_pri_pool` | query | boolean or null |  | Filter matches based on whether they are in the low priority pool. |
| `is_new_player_pool` | query | boolean or null |  | Filter matches based on whether they are in the new player pool. |
| `account_ids` | query | array of integer or null |  | Filter matches by account IDs of players that participated in the match. |
| `only_filtered_players` | query | boolean |  | Only include the players matching `account_ids` in the `players` array instead of all players of the match. |
| `hero_ids` | query | string or null |  | Filter matches based on the hero IDs. |
| `item_filter_hero_id` | query | integer or null |  | Hero ID to scope item filters to. |
| `include_item_ids` | query | string or null |  | Comma separated list of item ids to include. |
| `exclude_item_ids` | query | string or null |  | Comma separated list of item ids to exclude. |
| `extra_match_columns` | query | string or null |  | Comma separated list of extra match-level columns to include in the response. |
| `extra_player_columns` | query | string or null |  | Comma separated list of extra player-level columns to include in the response. |
| `order_by` | query | string (`match_id`, `start_time`, `average_badge`) |  | The field to order the results by. |
| `order_direction` | query | string (`desc`, `asc`) |  | The direction to order the results by. |
| `limit` | query | integer | `1000` | The maximum number of matches to return. |
| `format` | query | string (`json`, `ndjson`) | `json` | The response format. |

Response: array of object. **The spec gives no fields**; see [Match metadata, as returned](#match-metadata-as-returned).

Rate limits:

> The ClickHouse budget is shared by analytics routes and their aliases, player rank distribution, hero stats, mate stats, enemy stats, year recap, match history, recent matches, both command resolvers, `GET /v1/matches/metadata` and `POST /v1/graphql`. Requests are charged for the compressed megabytes ClickHouse reads (see the `X-CH-Read-Compressed-Bytes` response header). Each megabyte counts as one unit by default, 2.7 units on `GET /v1/matches/metadata` and 1.5 units on `POST /v1/graphql`. Responses served from a cache cost next to nothing. A request is admitted while any budget is left, so an expensive one can take you past the limit until its cost leaves the window. Narrow time ranges and filters, request fewer matches or select fewer fields to read less. At most 16 of your requests to these endpoints run at once on each server; more get a 429 with `Retry-After: 1`.

| Type | Limit |
| ---- | ----- |
| IP | 26000 MB/min, 65000 MB/h |
| Key | 104000 MB/min, 520000 MB/h |
| Global | - |

### `GET /v1/matches/{match_id}/metadata`

One match in full. Used by `deadlock.match_participants, match_builds, metadata_report`.

This endpoint returns the match metadata for the given `match_id` parsed into JSON.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `match_id` | path | integer |  | The match ID |
| `is_custom` | query | boolean or null |  |  |
| `disable_steam` | query | boolean or null |  | If `true`, skip the Steam fallback when the metadata is not available in S3 and return an error instead. |

Response: object. **The spec gives no fields**; see [Match metadata, as returned](#match-metadata-as-returned).

Rate limits:

| Type | Limit |
| ---- | ----- |
| IP | From cache: 100req/s<br>From S3: 100req/10s<br>From Steam: 3req/h |
| Key | From cache: -<br>From S3: 100req/s<br>From Steam: 300req/h |
| Global | From cache: -<br>From S3: 700req/s<br>From Steam: 1500req/h |

### `GET /v1/players/{account_id}/match-history`

A player's matches. Used by `deadlock.hero_stats_from_history, _team_block, match_compositions`.

This endpoint returns the player match history for the given `account_id`.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `account_id` | path | integer |  | The players `SteamID3` |
| `force_refetch` | query | boolean |  | Refetch the match history from Steam, even if it is already cached in `ClickHouse`. |

Response: array of PlayerMatchHistoryEntry

| Field | Type | Req | Notes |
|---|---|---|---|
| `[].abandoned_time_s` | integer or null |  |  |
| `[].account_id` | integer | yes |  |
| `[].brawl_avg_round_time_s` | integer or null |  |  |
| `[].brawl_score_team0` | integer or null |  |  |
| `[].brawl_score_team1` | integer or null |  |  |
| `[].denies` | integer | yes |  |
| `[].game_mode` | integer | yes |  |
| `[].hero_id` | integer | yes | See more: <https://api.deadlock-api.com/v1/assets/heroes> |
| `[].hero_level` | integer | yes |  |
| `[].last_hits` | integer | yes |  |
| `[].low_pri_pool` | boolean or null |  | Whether the match was played in the low priority pool. |
| `[].match_duration_s` | integer | yes |  |
| `[].match_id` | integer | yes |  |
| `[].match_mode` | integer | yes |  |
| `[].match_result` | integer | yes |  |
| `[].net_worth` | integer | yes |  |
| `[].objectives_mask_team0` | integer | yes |  |
| `[].objectives_mask_team1` | integer | yes |  |
| `[].player_assists` | integer | yes |  |
| `[].player_deaths` | integer | yes |  |
| `[].player_kills` | integer | yes |  |
| `[].player_match_outcome` | integer | yes | How the match was scored for the player: 0 = invalid, 1 = win, 2 = loss, 3 = penalized, 4 = penalized party, 5 = not scored. |
| `[].player_team` | integer | yes |  |
| `[].ranked_calibration_match` | integer or null |  | Non-zero if this match counted towards the player's ranked calibration. |
| `[].ranked_delta` | integer or null |  | The ranked progress change the player got from this match. |
| `[].ranked_display_badge` | integer or null |  | The ranked badge shown for the player after the match (tier = first digits, subtier = last digit). |
| `[].ranked_used_demotion_protection` | boolean or null |  | Whether the player's demotion protection absorbed a loss in this match. |
| `[].start_time` | integer | yes |  |

Rate limits:

> The ClickHouse budget is shared by analytics routes and their aliases, player rank distribution, hero stats, mate stats, enemy stats, year recap, match history, recent matches, both command resolvers, `GET /v1/matches/metadata` and `POST /v1/graphql`. Requests are charged for the compressed megabytes ClickHouse reads (see the `X-CH-Read-Compressed-Bytes` response header). Each megabyte counts as one unit by default, 2.7 units on `GET /v1/matches/metadata` and 1.5 units on `POST /v1/graphql`. Responses served from a cache cost next to nothing. A request is admitted while any budget is left, so an expensive one can take you past the limit until its cost leaves the window. Narrow time ranges and filters, request fewer matches or select fewer fields to read less. At most 16 of your requests to these endpoints run at once on each server; more get a 429 with `Retry-After: 1`.

| Type | Limit |
| ---- | ----- |
| IP | Steam for bot friends: 10req/h<br>Steam with `force_refetch=true`: 1req/h<br>ClickHouse reads: 26000 MB/min, 65000 MB/h |
| Key | Steam for bot friends: 300req/h<br>Steam with `force_refetch=true`: 5req/h<br>ClickHouse reads: 104000 MB/min, 520000 MB/h |
| Global | Steam for bot friends: 1500req/h<br>Steam with `force_refetch=true`: 10req/h<br>ClickHouse reads: - |

### `GET /v1/players/rank`

Ranks for many accounts. Used by `team_ranks.fetch_badges`.

Returns the rank of each player at the end of their latest ranked match, the batch form of `/v1/players/{account_id}/rank`.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `account_ids` | query | array of integer |  | Comma separated list of account ids, in `SteamID3` or `SteamID64` format. |

Response: array of AccountRank

| Field | Type | Req | Notes |
|---|---|---|---|
| `[].badge` | integer | yes | Rank badge, `tier * 10 + subrank`, including the progress the last ranked match awarded. |
| `[].last_match` | LastRankedMatch or null |  |  |
| `[].rank` | integer | yes | Rank tier, `0` when unknown. |
| `[].subrank` | integer | yes | Sub-rank within the tier, `0` when unknown. |
| `[].account_id` | integer | yes | The players `SteamID3` |

Rate limits:

> Shared by all rank endpoints. Each requested account counts as one, so a batch of 100 accounts uses as much as 100 single lookups.

| Type | Limit |
| ---- | ----- |
| IP | 10000 accounts/min, 100000 accounts/h |
| Key | 50000 accounts/min, 500000 accounts/h |
| Global | 60000 accounts/min |

### `GET /v1/players/{account_id}/rank`

One account's rank. Used by `deadlock.get_rank`.

Returns the player's rank at the end of their latest ranked match, i.e.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `account_id` | path | integer |  | The players `SteamID3` |

Response: RankResponse

| Field | Type | Req | Notes |
|---|---|---|---|
| `badge` | integer | yes | Rank badge, `tier * 10 + subrank`, including the progress the last ranked match awarded. |
| `last_match` | LastRankedMatch or null |  |  |
| `rank` | integer | yes | Rank tier, `0` when unknown. |
| `subrank` | integer | yes | Sub-rank within the tier, `0` when unknown. |

Rate limits:

> Shared by all rank endpoints. Each requested account counts as one, so a batch of 100 accounts uses as much as 100 single lookups.

| Type | Limit |
| ---- | ----- |
| IP | 10000 accounts/min, 100000 accounts/h |
| Key | 50000 accounts/min, 500000 accounts/h |
| Global | 60000 accounts/min |

### `GET /v1/players/steam`

Steam names. Used by `deadlock.steam_profiles`.

This endpoint returns Steam profiles of players.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `account_ids` | query | array of integer |  | Comma separated list of account ids, in `SteamID3` or `SteamID64` format. |
| `refresh` | query | boolean |  | Refresh the listed profiles from the Steam Web API before returning. |

Response: array of SteamProfile

| Field | Type | Req | Notes |
|---|---|---|---|
| `[].account_id` | integer | yes |  |
| `[].avatar` | string | yes |  |
| `[].avatarfull` | string | yes |  |
| `[].avatarmedium` | string | yes |  |
| `[].countrycode` | string or null |  |  |
| `[].friends` | array of SteamFriend | yes |  |
| `[].friends.account_id` | integer | yes |  |
| `[].friends.friend_since` | string | yes |  |
| `[].last_team_avg_badge` | integer or null |  |  |
| `[].last_updated` | string | yes |  |
| `[].matches_played_last_30d` | integer | yes |  |
| `[].personaname` | string | yes |  |
| `[].profileurl` | string | yes |  |
| `[].realname` | string or null |  |  |

Rate limits:

> Each requested account counts as one, so a batch of 100 accounts uses as much as 100 single lookups.

| Type | Limit |
| ---- | ----- |
| IP | Read: 60000 accounts/min, 400000 accounts/h<br>Refresh: 3req/min, 15req/h |
| Key | Read: 100000 accounts/min, 1000000 accounts/h<br>Refresh: 10req/min, 60req/h |
| Global | Read: 150000 accounts/min<br>Refresh: 30req/min, 200req/h |

### `GET /v1/players/hero-stats`

Per-hero stats for accounts. Used by `deadlock.hero_stats`.

This endpoint returns statistics for each hero played by a given player account.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `account_ids` | query | array of integer |  | Comma separated list of account ids, in `SteamID3` or `SteamID64` format. |
| `game_mode` | query | string or null | `normal` | Comma-separated game modes. |
| `match_mode` | query | string or null |  | Filter matches based on the match mode. |
| `hero_ids` | query | string or null |  | Filter matches based on the hero IDs. |
| `min_unix_timestamp` | query | integer or null |  | Filter matches based on their start time (Unix timestamp). |
| `max_unix_timestamp` | query | integer or null |  | Filter matches based on their start time (Unix timestamp). |
| `min_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `max_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `min_networth` | query | integer or null |  | Filter players based on their final net worth. |
| `max_networth` | query | integer or null |  | Filter players based on their final net worth. |
| `min_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `max_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `min_match_id` | query | integer or null |  | Filter matches based on their ID. |
| `max_match_id` | query | integer or null |  | Filter matches based on their ID. |

Response: array of HeroStats

| Field | Type | Req | Notes |
|---|---|---|---|
| `[].account_id` | integer | yes |  |
| `[].accuracy` | number | yes |  |
| `[].assists` | integer | yes |  |
| `[].assists_per_min` | number | yes |  |
| `[].avg_first_permanent_buff_time_s` | number or null |  | Average game time (seconds) of the first permanent buff pickup, over matches with pickup timings (build 6712+, at least one permanent pickup), `null` without a… |
| `[].creeps_per_min` | number | yes |  |
| `[].crit_shot_rate` | number | yes |  |
| `[].damage_mitigated_per_min` | number | yes |  |
| `[].damage_per_min` | number | yes |  |
| `[].damage_per_soul` | number | yes |  |
| `[].damage_taken_per_min` | number | yes |  |
| `[].damage_taken_per_soul` | number | yes |  |
| `[].deaths` | integer | yes |  |
| `[].deaths_per_min` | number | yes |  |
| `[].denies_per_match` | number | yes |  |
| `[].denies_per_min` | number | yes |  |
| `[].ending_level` | number | yes |  |
| `[].hero_id` | integer | yes | See more: <https://api.deadlock-api.com/v1/assets/heroes> |
| `[].kills` | integer | yes |  |
| `[].kills_per_min` | number | yes |  |
| `[].last_hits_per_min` | number | yes |  |
| `[].last_played` | integer | yes |  |
| `[].matches` | array of integer | yes |  |
| `[].matches_played` | integer | yes |  |
| `[].mvp_rank_counts` | array of integer | yes | Matches by the MVP rank Valve awarded the player: index 0 is rank 1 (MVP), index 1 is rank 2, index 2 is rank 3. |
| `[].mvp_rated_matches` | integer | yes | Matches played since Valve started reporting MVP ranks (2026-01-06). |
| `[].networth_per_min` | number | yes |  |
| `[].obj_damage_per_min` | number | yes |  |
| `[].obj_damage_per_soul` | number | yes |  |
| `[].permanent_buff_matches` | integer | yes | Matches that carry buff pickup counts. |
| `[].permanent_buffs` | integer | yes | Permanent buff (power-up) pickups over the `permanent_buff_matches` matches. |
| `[].permanent_buffs_per_min` | number or null |  | Permanent buff pickups per minute over the `permanent_buff_matches` matches, `null` without any. |
| `[].time_played` | integer | yes |  |
| `[].total_boss_damage` | integer | yes |  |
| `[].total_creep_damage` | integer | yes |  |
| `[].total_neutral_damage` | integer | yes |  |
| `[].total_player_damage` | integer | yes |  |
| `[].total_player_damage_taken` | integer | yes |  |
| `[].wins` | integer | yes |  |

Rate limits:

> The ClickHouse budget is shared by analytics routes and their aliases, player rank distribution, hero stats, mate stats, enemy stats, year recap, match history, recent matches, both command resolvers, `GET /v1/matches/metadata` and `POST /v1/graphql`. Requests are charged for the compressed megabytes ClickHouse reads (see the `X-CH-Read-Compressed-Bytes` response header). Each megabyte counts as one unit by default, 2.7 units on `GET /v1/matches/metadata` and 1.5 units on `POST /v1/graphql`. Responses served from a cache cost next to nothing. A request is admitted while any budget is left, so an expensive one can take you past the limit until its cost leaves the window. Narrow time ranges and filters, request fewer matches or select fewer fields to read less. At most 16 of your requests to these endpoints run at once on each server; more get a 429 with `Retry-After: 1`.

| Type | Limit |
| ---- | ----- |
| IP | 26000 MB/min, 65000 MB/h |
| Key | 104000 MB/min, 520000 MB/h |
| Global | - |

### `GET /v1/analytics/item-stats`

Item buy rates and win rates. Used by `deadlock.buy_order, app.load_buy_raw`.

Retrieves item statistics based on historical match data.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `bucket` | query | string (`no_bucket`, `hero`, `team`, `enemy_hero`, `start_time_hour`, `start_time_day`, `start_time_week`, `start_time_month`, `game_time_min`, `game_time_normalized_percentage`, `net_worth_by_1000`, `net_worth_by_2000`, `net_worth_by_3000`, `net_worth_by_5000`, `net_worth_by_10000`, `final_net_worth_by_1000`, `final_net_worth_by_2000`, `final_net_worth_by_3000`, `final_net_worth_by_5000`, `final_net_worth_by_10000`, `imbued_ability`) |  | Bucket allows you to group the stats by a specific field. |
| `game_mode` | query | string or null | `normal` | Comma-separated game modes. |
| `match_mode` | query | string or null |  | Filter matches based on the match mode. |
| `hero_ids` | query | string or null |  | Filter matches based on the hero IDs. |
| `hero_id` | query | integer or null |  | Filter matches based on the hero ID. |
| `enemy_hero_ids` | query | string or null |  | Filter to matches where one or more of these heroes were on the opposing team. |
| `enemy_hero_ids_all_match` | query | boolean or null |  | When `true`, requires *all* of the specified `enemy_hero_ids` to be on the same enemy team. |
| `min_enemy_networth` | query | integer or null |  | Filter the specified enemy hero(es) by their final net worth. |
| `max_enemy_networth` | query | integer or null |  | Filter the specified enemy hero(es) by their final net worth. |
| `same_lane_filter` | query | boolean or null |  | When `true`, only counts buyers in the same `assigned_lane` as one of the specified enemy heroes. |
| `min_unix_timestamp` | query | integer or null | `1794528000` | Filter matches based on their start time (Unix timestamp). |
| `max_unix_timestamp` | query | integer or null |  | Filter matches based on their start time (Unix timestamp). |
| `min_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `max_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `min_networth` | query | integer or null |  | Filter players based on their final net worth. |
| `max_networth` | query | integer or null |  | Filter players based on their final net worth. |
| `min_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `max_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `min_match_id` | query | integer or null |  | Filter matches based on their ID. |
| `max_match_id` | query | integer or null |  | Filter matches based on their ID. |
| `include_item_ids` | query | array of integer or null |  | Comma separated list of item ids to include. |
| `exclude_item_ids` | query | array of integer or null |  | Comma separated list of item ids to exclude. |
| `ability_order_prefix` | query | array of integer or null |  | Comma separated list of ability ids: only players whose ability upgrade order starts with exactly this sequence (one entry per ability point spent, unlocks included; see `ability_unlock_order_prefix` to match only the u… |
| `ability_unlock_order_prefix` | query | array of integer or null |  | Comma separated list of ability ids: only players who unlocked (put their first point into) their abilities in exactly this order, e.g. |
| `hero_build_id` | query | integer or null |  | Only players who started the match with this hero build selected (the first build they had selected when the game started). |
| `min_matches` | query | integer or null | `20` | The minimum number of matches played for an item to be included in the response. |
| `max_matches` | query | integer or null |  | The maximum number of matches played for an item to be included in the response. |
| `account_id` | query | integer or null |  | Filter for matches with a specific player account ID. |
| `account_ids` | query | array of integer or null |  | Comma separated list of account ids to include |
| `min_bought_at_s` | query | integer or null |  | Filter items bought after this game time (seconds). |
| `max_bought_at_s` | query | integer or null |  | Filter items bought before this game time (seconds). |
| `item_order` | query | array of string or null |  | Filter by purchase order. |
| `corrupted_items` | query | string (`exclude`, `include`, `only`) or null |  | How to count corrupted items (build 6712+: a T3/T4 upgrade that the Broker swapped for a corrupted version with the same item id). |
| `include_corrupted_items` | query | boolean or null | `False` | Deprecated alias of `corrupted_items=include`. |
| `enhanced_items` | query | string (`include`, `exclude`, `only`) |  | How to count enhanced items (Street Brawl only: a draft pick that is the enhanced version of an upgrade, with the same item id). |

Response: array of ItemStats

| Field | Type | Req | Notes |
|---|---|---|---|
| `[].avg_buy_time_relative` | number | yes | Average buy time as percentage of match duration |
| `[].avg_buy_time_s` | number | yes | Average buy time in seconds (absolute) |
| `[].avg_sell_time_relative` | number | yes | Average sell time as percentage of match duration (for items that were sold) |
| `[].avg_sell_time_s` | number | yes | Average sell time in seconds (absolute, for items that were sold) |
| `[].bucket` | integer | yes |  |
| `[].item_id` | integer | yes | See more: <https://api.deadlock-api.com/v1/assets/items> |
| `[].losses` | integer | yes |  |
| `[].matches` | integer | yes |  |
| `[].players` | integer | yes |  |
| `[].sold` | integer |  | How many of the `matches` purchases were sold again. |
| `[].wins` | integer | yes |  |

Rate limits:

> The ClickHouse budget is shared by analytics routes and their aliases, player rank distribution, hero stats, mate stats, enemy stats, year recap, match history, recent matches, both command resolvers, `GET /v1/matches/metadata` and `POST /v1/graphql`. Requests are charged for the compressed megabytes ClickHouse reads (see the `X-CH-Read-Compressed-Bytes` response header). Each megabyte counts as one unit by default, 2.7 units on `GET /v1/matches/metadata` and 1.5 units on `POST /v1/graphql`. Responses served from a cache cost next to nothing. A request is admitted while any budget is left, so an expensive one can take you past the limit until its cost leaves the window. Narrow time ranges and filters, request fewer matches or select fewer fields to read less. At most 16 of your requests to these endpoints run at once on each server; more get a 429 with `Retry-After: 1`.

| Type | Limit |
| ---- | ----- |
| IP | 26000 MB/min, 65000 MB/h |
| Key | 104000 MB/min, 520000 MB/h |
| Global | - |

### `GET /v1/analytics/item-flow-stats`

Item purchase paths. Used by `deadlock.item_flow`.

Retrieves item build-flow statistics: per-phase item win/pick rates and the transitions between them.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `phase_interval_s` | query | integer or null | `600` | Deprecated/unused. |
| `phase_count` | query | integer or null | `4` | Number of round columns when filtering to `street_brawl` alone. |
| `game_mode` | query | string or null | `normal` | Comma-separated game modes. |
| `match_mode` | query | string or null |  | Filter matches based on the match mode. |
| `hero_ids` | query | string or null |  | Filter matches based on the hero IDs. |
| `min_unix_timestamp` | query | integer or null | `1794528000` | Filter matches based on their start time (Unix timestamp). |
| `max_unix_timestamp` | query | integer or null |  | Filter matches based on their start time (Unix timestamp). |
| `min_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `max_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `min_networth` | query | integer or null |  | Filter players based on their final net worth. |
| `max_networth` | query | integer or null |  | Filter players based on their final net worth. |
| `min_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `max_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `min_match_id` | query | integer or null |  | Filter matches based on their ID. |
| `max_match_id` | query | integer or null |  | Filter matches based on their ID. |
| `min_matches` | query | integer or null | `20` | The minimum number of matches for a node or edge to be included in the response. |
| `account_ids` | query | array of integer or null |  | Comma separated list of account ids to include |
| `include_item_ids` | query | array of integer or null |  | Comma separated list of item ids to include (only players who have purchased these items). |
| `exclude_item_ids` | query | array of integer or null |  | Comma separated list of item ids to exclude (only players who have not purchased these items). |
| `ability_order_prefix` | query | array of integer or null |  | Comma separated list of ability ids: only players whose ability upgrade order starts with exactly this sequence (one entry per ability point spent, unlocks included; see `ability_unlock_order_prefix` to match only the u… |
| `ability_unlock_order_prefix` | query | array of integer or null |  | Comma separated list of ability ids: only players who unlocked (put their first point into) their abilities in exactly this order, e.g. |
| `locked_item_ids` | query | array of integer or null |  | Comma separated list of item ids forming a "locked" build path. |
| `locked_columns` | query | array of integer or null |  | Comma separated 0-based stage column indices for each `locked_item_ids` entry (time phase for `normal`, round for `street_brawl`). |

Response: ItemFlowStats

| Field | Type | Req | Notes |
|---|---|---|---|
| `baseline` | ItemFlowSummary | yes | Totals ignoring the locked build path (item filters only). |
| `baseline.avg_duration_s` | number | yes | Average match duration (seconds) of the population. |
| `baseline.avg_net_worth` | number | yes | Average final net worth of the population. |
| `baseline.losses` | integer | yes |  |
| `baseline.matches` | integer | yes |  |
| `baseline.players` | integer | yes |  |
| `baseline.total_assists` | integer | yes |  |
| `baseline.total_deaths` | integer | yes |  |
| `baseline.total_kills` | integer | yes |  |
| `baseline.wins` | integer | yes |  |
| `edges` | array of ItemFlowEdge | yes |  |
| `edges.from_column` | integer | yes | The column of the source item. |
| `edges.from_item_id` | integer | yes |  |
| `edges.losses` | integer | yes |  |
| `edges.matches` | integer | yes |  |
| `edges.to_item_id` | integer | yes |  |
| `edges.wins` | integer | yes |  |
| `leave_one_out` | array of ItemFlowLeaveOneOut | yes | One entry per locked item, in request order: the totals of the locked build path without that item. |
| `leave_one_out.column` | integer | yes | Its locked stage column. |
| `leave_one_out.item_id` | integer | yes | The locked item left out. |
| `leave_one_out.matches` | integer | yes |  |
| `leave_one_out.wins` | integer | yes |  |
| `nodes` | array of ItemFlowNode | yes |  |
| `nodes.adjusted_win_rate` | number | yes | Win rate standardized to the stage's net-worth-at-buy distribution, removing the "richer buyers win more" confound. |
| `nodes.avg_net_worth_at_buy` | number | yes | Average net worth of buyers at the moment they bought this item (confound visibility). |
| `nodes.column` | integer | yes | The phase column (0-based) the item was bought in. |
| `nodes.item_id` | integer | yes | See more: <https://api.deadlock-api.com/v1/assets/items> |
| `nodes.losses` | integer | yes |  |
| `nodes.matches` | integer | yes |  |
| `nodes.players` | integer | yes |  |
| `nodes.total_assists` | integer | yes |  |
| `nodes.total_deaths` | integer | yes |  |
| `nodes.total_kills` | integer | yes |  |
| `nodes.wins` | integer | yes |  |
| `reached_per_column` | array of integer | yes | Distinct baseline games that bought any upgrade in each stage column (index = column). |
| `reached_wins_per_column` | array of integer |  | Of `reached_per_column`, the games that were won (index = column). |
| `summary` | ItemFlowSummary | yes | Totals for the locked build-path population (all filters applied). |
| `summary.avg_duration_s` | number | yes | Average match duration (seconds) of the population. |
| `summary.avg_net_worth` | number | yes | Average final net worth of the population. |
| `summary.losses` | integer | yes |  |
| `summary.matches` | integer | yes |  |
| `summary.players` | integer | yes |  |
| `summary.total_assists` | integer | yes |  |
| `summary.total_deaths` | integer | yes |  |
| `summary.total_kills` | integer | yes |  |
| `summary.wins` | integer | yes |  |
| `summary_reached_per_column` | array of integer |  | `reached_per_column` for the locked build path's games (`summary`). |
| `summary_reached_wins_per_column` | array of integer |  | Of `summary_reached_per_column`, the games that were won (index = column). |

Rate limits:

> The ClickHouse budget is shared by analytics routes and their aliases, player rank distribution, hero stats, mate stats, enemy stats, year recap, match history, recent matches, both command resolvers, `GET /v1/matches/metadata` and `POST /v1/graphql`. Requests are charged for the compressed megabytes ClickHouse reads (see the `X-CH-Read-Compressed-Bytes` response header). Each megabyte counts as one unit by default, 2.7 units on `GET /v1/matches/metadata` and 1.5 units on `POST /v1/graphql`. Responses served from a cache cost next to nothing. A request is admitted while any budget is left, so an expensive one can take you past the limit until its cost leaves the window. Narrow time ranges and filters, request fewer matches or select fewer fields to read less. At most 16 of your requests to these endpoints run at once on each server; more get a 429 with `Retry-After: 1`.

| Type | Limit |
| ---- | ----- |
| IP | 26000 MB/min, 65000 MB/h |
| Key | 104000 MB/min, 520000 MB/h |
| Global | - |

### `GET /v1/analytics/ability-order-stats`

Ability upgrade orders. Used by `deadlock.ability_order`.

Retrieves statistics for the ability order of a hero.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `hero_id` | query | integer |  | See more: <https://api.deadlock-api.com/v1/assets/heroes> |
| `game_mode` | query | string or null | `normal` | Comma-separated game modes. |
| `match_mode` | query | string or null |  | Filter matches based on the match mode. |
| `min_unix_timestamp` | query | integer or null | `1794528000` | Filter matches based on their start time (Unix timestamp). |
| `max_unix_timestamp` | query | integer or null |  | Filter matches based on their start time (Unix timestamp). |
| `min_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `max_duration_s` | query | integer or null |  | Filter matches based on their duration in seconds (up to 7000s). |
| `min_ability_upgrades` | query | integer or null |  | Filter players based on their minimum number of ability upgrades over the whole match. |
| `max_ability_upgrades` | query | integer or null |  | Filter players based on their maximum number of ability upgrades over the whole match. |
| `min_networth` | query | integer or null |  | Filter players based on their final net worth. |
| `max_networth` | query | integer or null |  | Filter players based on their final net worth. |
| `min_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `max_average_badge` | query | integer or null |  | Filter matches based on the average badge level (tier = first digits, subtier = last digit) of *both* teams involved. |
| `min_match_id` | query | integer or null |  | Filter matches based on their ID. |
| `max_match_id` | query | integer or null |  | Filter matches based on their ID. |
| `min_matches` | query | integer or null | `10` | The minimum number of matches played for an ability order (on `/ability-order-tree`: an order prefix, on `/ability-max-first-stats`: an ability) to be included in the response. |
| `account_id` | query | integer or null |  | Filter for matches with a specific player account ID. |
| `account_ids` | query | array of integer or null |  | Comma separated list of account ids to include |
| `hero_build_id` | query | integer or null |  | Only players who started the match with this hero build selected. |
| `include_item_ids` | query | array of integer or null |  | Comma separated list of item ids to include (only players who have purchased these items). |
| `exclude_item_ids` | query | array of integer or null |  | Comma separated list of item ids to exclude (only players who have not purchased these items). |
| `ability_order_prefix` | query | array of integer or null |  | Comma separated list of ability ids: only players whose ability upgrade order starts with exactly this sequence (one entry per ability point spent, unlocks included; see `ability_unlock_order_prefix` to match only the u… |
| `ability_unlock_order_prefix` | query | array of integer or null |  | Comma separated list of ability ids: only players who unlocked (put their first point into) their abilities in exactly this order, e.g. |

Response: array of AnalyticsAbilityOrderStats

| Field | Type | Req | Notes |
|---|---|---|---|
| `[].abilities` | array of integer | yes | See more: <https://api.deadlock-api.com/v1/assets/heroes> |
| `[].avg_upgrade_times_s` | array of number | yes | Average game time (in seconds) at which each upgrade in `abilities` was bought, index-aligned with `abilities`. |
| `[].losses` | integer | yes |  |
| `[].matches` | integer | yes |  |
| `[].players` | integer | yes |  |
| `[].total_assists` | integer | yes |  |
| `[].total_deaths` | integer | yes |  |
| `[].total_kills` | integer | yes |  |
| `[].wins` | integer | yes |  |

Rate limits:

> The ClickHouse budget is shared by analytics routes and their aliases, player rank distribution, hero stats, mate stats, enemy stats, year recap, match history, recent matches, both command resolvers, `GET /v1/matches/metadata` and `POST /v1/graphql`. Requests are charged for the compressed megabytes ClickHouse reads (see the `X-CH-Read-Compressed-Bytes` response header). Each megabyte counts as one unit by default, 2.7 units on `GET /v1/matches/metadata` and 1.5 units on `POST /v1/graphql`. Responses served from a cache cost next to nothing. A request is admitted while any budget is left, so an expensive one can take you past the limit until its cost leaves the window. Narrow time ranges and filters, request fewer matches or select fewer fields to read less. At most 16 of your requests to these endpoints run at once on each server; more get a 429 with `Retry-After: 1`.

| Type | Limit |
| ---- | ----- |
| IP | 26000 MB/min, 65000 MB/h |
| Key | 104000 MB/min, 520000 MB/h |
| Global | - |

### `GET /v1/assets/heroes`

Hero names and ids (heroes.json). Used by `deadlock.heroes`.

Returns the per-hero metadata used by the game client, parsed from the patch's KV3 source files.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `language` | query | string (`brazilian`, `bulgarian`, `czech`, `danish`, `dutch`, `english`, `finnish`, `french`, `german`, `greek`, `hungarian`, `indonesian`, `italian`, `japanese`, `koreana`, `latam`, `norwegian`, `polish`, `portuguese`, `romanian`, `russian`, `schinese`, `spanish`, `swedish`, `tchinese`, `thai`, `turkish`, `ukrainian`, `vietnamese`) or null |  | Language code. |
| `client_version` | query | integer or null |  | Client/game version (e.g. |
| `only_active` | query | boolean or null |  | When true, hides heroes that aren't player-selectable or are disabled / in-development. |

Response: array of Hero

| Field | Type | Req | Notes |
|---|---|---|---|
| `[].assigned_players_only` | boolean | yes | `m_bAssignedPlayersOnly` was removed in build 6711; always `false` since. |
| `[].class_name` | string | yes |  |
| `[].colors` | HeroColors | yes |  |
| `[].colors.style` | array of integer or null |  |  |
| `[].colors.style_hex` | string or null |  |  |
| `[].colors.ui` | array of integer | yes |  |
| `[].complexity` | integer | yes |  |
| `[].cost_bonuses` | HashMap_ItemSlotType_Vec_MapModCostBonus or null |  |  |
| `[].description` | HeroDescription | yes |  |
| `[].description.lore` | string or null |  |  |
| `[].description.playstyle` | string or null |  |  |
| `[].description.role` | string or null |  |  |
| `[].development_state` | HeroDevelopmentState or null |  |  |
| `[].disabled` | boolean | yes |  |
| `[].gender` | string or null |  | Hero gender (`m_strHeroGender`, build 6711+), e.g. |
| `[].gun_tag` | string or null |  |  |
| `[].hero_stats_ui` | HeroStatsUI | yes |  |
| `[].hero_stats_ui.display_stats` | array of HeroStatsUIDisplay | yes |  |
| `[].hero_stats_ui.weapon_stat_display` | string | yes |  |
| `[].hero_type` | HeroType or null |  |  |
| `[].hideout_rich_presence` | string or null |  |  |
| `[].id` | integer | yes |  |
| `[].images` | HeroImages | yes |  |
| `[].images.background_image` | string or null |  |  |
| `[].images.background_image_webp` | string or null |  |  |
| `[].images.hero_card_critical` | string or null |  |  |
| `[].images.hero_card_critical_webp` | string or null |  |  |
| `[].images.hero_card_gloat` | string or null |  |  |
| `[].images.hero_card_gloat_webp` | string or null |  |  |
| `[].images.icon_hero_card` | string or null |  |  |
| `[].images.icon_hero_card_webp` | string or null |  |  |
| `[].images.icon_image_small` | string or null |  |  |
| `[].images.icon_image_small_webp` | string or null |  |  |
| `[].images.minimap_image` | string or null |  |  |
| `[].images.minimap_image_webp` | string or null |  |  |
| `[].images.name_image` | string or null |  |  |
| `[].images.top_bar_vertical_image` | string or null |  |  |
| `[].images.top_bar_vertical_image_webp` | string or null |  |  |
| `[].images.vote_sticker` | string or null |  | Hero release vote sticker (`m_strVoteSticker`, build 6711+). |
| `[].images.vote_sticker_webp` | string or null |  |  |
| `[].images.weapon_image` | string or null |  |  |
| `[].images.weapon_image_webp` | string or null |  |  |
| `[].in_development` | boolean | yes |  |
| `[].item_draft_bucketing` | HashMap_String_Option_DraftBucketing or null |  |  |
| `[].item_draft_weights` | HashMap_String_f64 or null |  |  |
| `[].item_slot_info` | HashMap_ItemSlotType_ItemSlotInfo | yes |  |
| `[].items` | HashMap_HeroItemType_String | yes |  |
| `[].level_info` | HashMap_String_LevelInfo | yes |  |
| `[].limited_testing` | boolean | yes |  |
| `[].models` | HashMap_String_String | yes | 3D model of the hero as a self-contained glTF binary (`.glb`), keyed by pose (e.g. |
| `[].name` | string | yes |  |
| `[].needs_testing` | boolean | yes |  |
| `[].physics` | HeroPhysics | yes |  |
| `[].physics.collision_height` | number or null |  |  |
| `[].physics.collision_radius` | number or null |  |  |
| `[].physics.footstep_sound_travel_distance_meters` | number or null |  |  |
| `[].physics.stealth_speed_meters_per_second` | number | yes |  |
| `[].physics.step_height` | number or null |  |  |
| `[].physics.step_sound_time` | number or null |  |  |
| `[].physics.step_sound_time_sprinting` | number or null |  |  |
| `[].player_selectable` | boolean | yes | Read from `m_bPlayerSelectable` on older builds; since build 6711 it is derived as `development_state == release`. |
| `[].popular_items` | HeroPopularItems or null |  |  |
| `[].prerelease_only` | boolean or null |  | Read from `m_bPrereleaseOnly` on older builds; since build 6711 it is derived as `development_state == pre_release`. |
| `[].purchase_bonuses` | HashMap_ItemSlotType_Vec_PurchaseBonus | yes | Deprecated: `m_mapPurchaseBonuses` was removed in build 6711, so this is always empty for newer builds. |
| `[].scaling_stats` | HashMap_String_ScalingStat | yes |  |
| `[].search_name` | string or null |  | Localized search name (`m_strHeroSearchName`, build 6711+). |
| `[].shop_stat_display` | ShopStatDisplay | yes |  |
| `[].shop_stat_display.spirit_stats_display` | ShopSpiritStatsDisplay | yes |  |
| `[].shop_stat_display.vitality_stats_display` | ShopVitalityStatsDisplay | yes |  |
| `[].shop_stat_display.weapon_stats_display` | ShopWeaponStatsDisplay | yes |  |
| `[].skin` | integer | yes |  |
| `[].standard_level_up_upgrades` | HashMap_String_f64 | yes |  |
| `[].starting_stats` | StartingStats | yes |  |
| `[].starting_stats.ability_resource_max` | StartingStat | yes |  |
| `[].starting_stats.ability_resource_regen_per_second` | StartingStat | yes |  |
| `[].starting_stats.air_dash_distance_in_meters` | StartingStat or null |  |  |
| `[].starting_stats.air_dash_duration` | StartingStat or null |  |  |
| `[].starting_stats.base_health_regen` | StartingStat | yes |  |
| `[].starting_stats.bullet_armor_damage_reduction` | StartingStat or null |  |  |
| `[].starting_stats.crit_damage_received_scale` | StartingStat | yes |  |
| `[].starting_stats.crouch_speed` | StartingStat | yes |  |
| `[].starting_stats.ground_dash_distance_in_meters` | StartingStat or null |  |  |
| `[].starting_stats.ground_dash_duration` | StartingStat or null |  |  |
| `[].starting_stats.heavy_melee_damage` | StartingStat | yes |  |
| `[].starting_stats.light_melee_damage` | StartingStat | yes |  |
| `[].starting_stats.max_health` | StartingStat | yes |  |
| `[].starting_stats.max_move_speed` | StartingStat | yes |  |
| `[].starting_stats.move_acceleration` | StartingStat | yes |  |
| `[].starting_stats.ooc_health_regen` | StartingStat or null |  |  |
| `[].starting_stats.proc_build_up_rate_scale` | StartingStat | yes |  |
| `[].starting_stats.reload_speed` | StartingStat | yes |  |
| `[].starting_stats.sprint_speed` | StartingStat | yes |  |
| `[].starting_stats.stamina` | StartingStat | yes |  |
| `[].starting_stats.stamina_regen_per_second` | StartingStat | yes |  |
| `[].starting_stats.tech_armor_damage_reduction` | StartingStat or null |  |  |
| `[].starting_stats.tech_duration` | StartingStat | yes |  |
| `[].starting_stats.tech_range` | StartingStat | yes |  |
| `[].starting_stats.weapon_power` | StartingStat | yes |  |
| `[].starting_stats.weapon_power_scale` | StartingStat | yes |  |
| `[].stats_display` | StatsDisplay | yes |  |
| `[].stats_display.health_header_stats` | array of string | yes |  |
| `[].stats_display.health_stats` | array of string | yes |  |
| `[].stats_display.magic_header_stats` | array of string | yes |  |
| `[].stats_display.magic_stats` | array of string | yes |  |
| `[].stats_display.weapon_header_stats` | array of string | yes |  |
| `[].stats_display.weapon_stats` | array of string | yes |  |
| `[].tags` | array of string | yes | Always emitted (empty if the hero declares no `m_vecHeroTags`). |

### `GET /v1/assets/items`

Item names and ids (items.json). Used by `deadlock.items`.

Returns the full per-patch item list — abilities, weapons, and upgrades.

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `language` | query | string (`brazilian`, `bulgarian`, `czech`, `danish`, `dutch`, `english`, `finnish`, `french`, `german`, `greek`, `hungarian`, `indonesian`, `italian`, `japanese`, `koreana`, `latam`, `norwegian`, `polish`, `portuguese`, `romanian`, `russian`, `schinese`, `spanish`, `swedish`, `tchinese`, `thai`, `turkish`, `ukrainian`, `vietnamese`) or null |  | Language code. |
| `client_version` | query | integer or null |  | Client/game version (e.g. |

Response: array of Item. **The spec gives no fields**; see [Match metadata, as returned](#match-metadata-as-returned).

### `GET /v1/assets/ranks`

Rank tier names (ranks.json). Used by `deadlock.ranks`.

Returns the 12 player ranks (tier, localized name, badge image URLs, hex color).

| Parameter | In | Type | Default | Notes |
|---|---|---|---|---|
| `language` | query | string (`brazilian`, `bulgarian`, `czech`, `danish`, `dutch`, `english`, `finnish`, `french`, `german`, `greek`, `hungarian`, `indonesian`, `italian`, `japanese`, `koreana`, `latam`, `norwegian`, `polish`, `portuguese`, `romanian`, `russian`, `schinese`, `spanish`, `swedish`, `tchinese`, `thai`, `turkish`, `ukrainian`, `vietnamese`) or null |  | Language code. |
| `client_version` | query | integer or null |  | Client/game version (e.g. |

Response: array of Rank

| Field | Type | Req | Notes |
|---|---|---|---|
| `[].color` | string | yes |  |
| `[].images` | RankImages | yes |  |
| `[].images.chalk` | string or null |  |  |
| `[].images.chalk_webp` | string or null |  |  |
| `[].images.large` | string or null |  |  |
| `[].images.large_subrank1` | string or null |  |  |
| `[].images.large_subrank1_webp` | string or null |  |  |
| `[].images.large_subrank2` | string or null |  |  |
| `[].images.large_subrank2_webp` | string or null |  |  |
| `[].images.large_subrank3` | string or null |  |  |
| `[].images.large_subrank3_webp` | string or null |  |  |
| `[].images.large_subrank4` | string or null |  |  |
| `[].images.large_subrank4_webp` | string or null |  |  |
| `[].images.large_subrank5` | string or null |  |  |
| `[].images.large_subrank5_webp` | string or null |  |  |
| `[].images.large_subrank6` | string or null |  |  |
| `[].images.large_subrank6_webp` | string or null |  |  |
| `[].images.large_webp` | string or null |  |  |
| `[].images.small` | string or null |  |  |
| `[].images.small_subrank1` | string or null |  |  |
| `[].images.small_subrank1_webp` | string or null |  |  |
| `[].images.small_subrank2` | string or null |  |  |
| `[].images.small_subrank2_webp` | string or null |  |  |
| `[].images.small_subrank3` | string or null |  |  |
| `[].images.small_subrank3_webp` | string or null |  |  |
| `[].images.small_subrank4` | string or null |  |  |
| `[].images.small_subrank4_webp` | string or null |  |  |
| `[].images.small_subrank5` | string or null |  |  |
| `[].images.small_subrank5_webp` | string or null |  |  |
| `[].images.small_subrank6` | string or null |  |  |
| `[].images.small_subrank6_webp` | string or null |  |  |
| `[].images.small_webp` | string or null |  |  |
| `[].images.subrank1` | string or null |  | Tier badge with the division numeral drawn on it, composed on demand by this API. |
| `[].images.subrank1_webp` | string or null |  |  |
| `[].images.subrank2` | string or null |  |  |
| `[].images.subrank2_webp` | string or null |  |  |
| `[].images.subrank3` | string or null |  |  |
| `[].images.subrank3_webp` | string or null |  |  |
| `[].images.subrank4` | string or null |  |  |
| `[].images.subrank4_webp` | string or null |  |  |
| `[].images.subrank5` | string or null |  |  |
| `[].images.subrank5_webp` | string or null |  |  |
| `[].images.subrank6` | string or null |  |  |
| `[].images.subrank6_webp` | string or null |  |  |
| `[].name` | string | yes |  |
| `[].tier` | integer | yes |  |

## Every endpoint

From the spec, by tag. Internal endpoints are left out.

### Accolades

- `GET /v1/assets/accolades` — List Accolades
- `GET /v1/assets/accolades/by-name/{name}` — Get Accolade By Name
- `GET /v1/assets/accolades/{accolade_id}` — Get Accolade

### Analytics

- `GET /v1/analytics/ability-max-first-stats` — Ability Max First Stats
- `GET /v1/analytics/ability-order-stats` — Ability Order Stats
- `GET /v1/analytics/ability-order-tree` — Ability Order Tree
- `GET /v1/analytics/badge-distribution` — Badge Distribution
- `GET /v1/analytics/buff-stats` — Buff Stats
- `GET /v1/analytics/build-item-stats` — Build Item Stats
- `GET /v1/analytics/game-stats` — Game Stats
- `GET /v1/analytics/hero-ban-stats` — Hero Ban Stats
- `GET /v1/analytics/hero-build-stats` — Hero Build Stats
- `GET /v1/analytics/hero-build-stats/{hero_id}` — Hero Build Stats (one hero)
- `GET /v1/analytics/hero-comb-stats` — Hero Comb Stats
- `GET /v1/analytics/hero-counter-stats` — Hero Counter Stats
- `GET /v1/analytics/hero-stats` — Hero Stats
- `GET /v1/analytics/hero-swap-stats` — Hero Swap Stats
- `GET /v1/analytics/hero-synergy-stats` — Hero Synergy Stats
- `GET /v1/analytics/item-flow-stats` — Item Flow Stats
- `GET /v1/analytics/item-permutation-stats` — Item Permutation Stats
- `GET /v1/analytics/item-stats` — Item Stats
- `GET /v1/analytics/item-wpa-stats` — Item WPA Stats
- `GET /v1/analytics/kill-death-stats` — Kill Death Stats
- `GET /v1/analytics/lane-matchup-stats` — Lane Matchup Stats (Subject to Change)
- `GET /v1/analytics/lane-soul-curve` — Lane Soul Curve (Subject to Change)
- `GET /v1/analytics/player-performance-curve` — Player Performance Curve
- `GET /v1/analytics/player-stats/metrics` — Player Stats Metrics
- `GET /v1/analytics/scoreboards/heroes` — Hero Scoreboard
- `GET /v1/analytics/scoreboards/players` — Player Scoreboard

### Assets Bucket

- `GET /v1/assets/fonts` — Fonts Index
- `GET /v1/assets/icons` — Icons Index
- `GET /v1/assets/images` — Images Index
- `GET /v1/assets/models` — Models Index
- `GET /v1/assets/sounds` — Sounds Index

### Build Tags

- `GET /v1/assets/build-tags` — List Build Tags
- `GET /v1/assets/build-tags/by-name/{name}` — Get Build Tag By Name
- `GET /v1/assets/build-tags/{build_tag_id}` — Get Build Tag

### Builds

- `GET /v1/builds` — Search
- `GET /v1/builds/by-author/{account_id}` — Fetch Live by Author
- `GET /v1/builds/{hero_id}/{build_id}` — Fetch Live

### Client Versions

- `GET /v1/assets/client-versions` — List Client Versions

### Colors

- `GET /v1/assets/colors` — List Colors

### Commands

- `GET /v1/commands/resolve` — Resolve Command
- `GET /v1/commands/variables/available` — Available Variables
- `GET /v1/commands/variables/resolve` — Resolve Variables
- `GET /v1/commands/widgets/versions` — Widget Versions

### Convars

- `GET /v1/assets/convars` — List Convars
- `GET /v1/assets/convars/{name}` — Get Convar

### Crosshair

- `GET /v1/crosshair/code/image` — Crosshair Code Image
- `GET /v1/crosshair/code/settings` — Crosshair Code Settings
- `GET /v1/crosshair/settings/code` — Crosshair Settings Code
- `GET /v1/crosshair/settings/image` — Crosshair Settings Image

### Custom Matches

- `POST /v1/matches/custom/create` — Create Match
- `POST /v1/matches/custom/{lobby_id}/leave` — Leave Lobby
- `POST /v1/matches/custom/{lobby_id}/ready` — Ready Up
- `POST /v1/matches/custom/{lobby_id}/start` — Start Match
- `POST /v1/matches/custom/{lobby_id}/unready` — Unready
- `GET /v1/matches/custom/{party_id}/match-id` — Get Match ID

### Demo

- `GET /v1/matches/demo/live/query` — Live Demo Query (SSE)
- `POST /v1/matches/demo/query` — Demo Query
- `GET /v1/matches/demo/query/{job_id}` — Demo Query Status
- `GET /v1/matches/demo/schema` — Demo Schema

### Generic Data

- `GET /v1/assets/generic-data` — Get Generic Data

### GraphQL

- `GET /v1/graphql` — GraphQL Playground

### Heroes

- `GET /v1/assets/heroes` — List Heroes
- `GET /v1/assets/heroes/by-name/{name}` — Get Hero By Name
- `GET /v1/assets/heroes/{hero_id}` — Get Hero

### Info

- `GET /v1/info` — API Info
- `GET /v1/info/health` — Health Check
- `GET /v1/info/live-requests` — Live Requests (SSE)

### Items

- `GET /v1/assets/items` — List Items
- `GET /v1/assets/items/by-hero-id/{id}` — List Items By Hero
- `GET /v1/assets/items/by-slot-type/{slot_type}` — List Items By Slot Type
- `GET /v1/assets/items/by-type/{type}` — List Items By Type
- `GET /v1/assets/items/{id_or_class_name}` — Get Item

### Leaderboard

- `GET /v1/leaderboard/{region}` — Leaderboard
- `GET /v1/leaderboard/{region}/raw` — Leaderboard as Protobuf
- `GET /v1/leaderboard/{region}/{hero_id}` — Hero Leaderboard
- `GET /v1/leaderboard/{region}/{hero_id}/raw` — Hero Leaderboard as Protobuf

### Map

- `GET /v1/assets/map` — Map

### Matches

- `GET /v1/matches/active` — Active
- `GET /v1/matches/active/raw` — Active as Protobuf
- `GET /v1/matches/live/urls` — Live Broadcast URLs
- `POST /v1/matches/live/urls` — Ingest Live Broadcast URLs
- `GET /v1/matches/metadata` — Bulk Metadata
- `GET /v1/matches/recently-fetched` — Recently Fetched
- `GET /v1/matches/{match_id}/live/url` — Live Broadcast URL
- `GET /v1/matches/{match_id}/metadata` — Metadata
- `GET /v1/matches/{match_id}/metadata/raw` — Metadata as Protobuf
- `GET /v1/matches/{match_id}/salts` — Salts

### Misc Entities

- `GET /v1/assets/misc-entities` — List Misc Entities
- `GET /v1/assets/misc-entities/{id_or_classname}` — Get Misc Entity

### Modifiers

- `GET /v1/assets/modifiers` — List Modifiers
- `GET /v1/assets/modifiers/{id_or_classname}` — Get Modifier

### NPC Units

- `GET /v1/assets/npc-units` — List NPC Units
- `GET /v1/assets/npc-units/{id_or_classname}` — Get NPC Unit

### Patches

- `GET /v1/patches` — Notes
- `GET /v1/patches/big-days` — Big Days
- `GET /v2/patches` — Notes

### Players

- `GET /v1/players/hero-stats` — Hero Stats
- `GET /v1/players/rank` — Batch Rank
- `GET /v1/players/rank/distribution` — Rank Distribution
- `GET /v1/players/rank/image` — Rank Avg Image
- `GET /v1/players/region` — Batch Region
- `GET /v1/players/{account_id}/enemy-stats` — Enemy Stats
- `GET /v1/players/{account_id}/match-history` — Match History
- `GET /v1/players/{account_id}/mate-stats` — Mate Stats
- `GET /v1/players/{account_id}/rank` — Rank
- `GET /v1/players/{account_id}/rank/image` — Rank Image
- `GET /v1/players/{account_id}/region` — Region

### Ranked Seasons

- `GET /v1/assets/ranked-seasons` — List Ranked Seasons

### Ranks

- `GET /v1/assets/ranks` — List Ranks
- `GET /v1/assets/ranks/{tier}` — Get Rank
- `GET /v1/assets/ranks/{tier}/{subrank}/image` — Rank Subrank Image

### SQL

- `GET /v1/sql` — Query
- `GET /v1/sql/tables` — List Tables
- `GET /v1/sql/tables/{table}/schema` — Table Schema

### Steam

- `GET /v1/players/steam` — Batch Steam Profile
- `GET /v1/players/steam-search` — Steam Profile Search

### Steam Info

- `GET /v1/assets/steam-info` — Get Steam Info
- `GET /v1/assets/steam-info/all` — Get All Steam Infos
