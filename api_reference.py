"""Write docs/API_REFERENCE.md from the API's OpenAPI spec and one live match.

    .venv/bin/python api_reference.py                  # default sample match
    .venv/bin/python api_reference.py --match 144923051

The spec documents most responses, but not match metadata, so those fields are
read from a real custom game fetched from both match endpoints. Re-run after any
API change and read the diff.
"""
import argparse
import datetime
import os
import re

from api import BASE, _fetch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "API_REFERENCE.md")
SAMPLE_MATCH = 144923051          # a league custom game, 28 Nov 2026

# Endpoints this project calls, and where.
USED = [
    ("/v1/matches/metadata", "Many matches at once: lineups, sides, winners, items",
     "deadlock.bulk_match_metadata, server.metadata"),
    ("/v1/matches/{match_id}/metadata", "One match in full", "deadlock.match_participants, match_builds, metadata_report"),
    ("/v1/players/{account_id}/match-history", "A player's matches", "deadlock.hero_stats_from_history, _team_block, match_compositions"),
    ("/v1/players/rank", "Ranks for many accounts", "team_ranks.fetch_badges"),
    ("/v1/players/{account_id}/rank", "One account's rank", "deadlock.get_rank"),
    ("/v1/players/steam", "Steam names", "deadlock.steam_profiles"),
    ("/v1/players/hero-stats", "Per-hero stats for accounts", "deadlock.hero_stats"),
    ("/v1/analytics/item-stats", "Item buy rates and win rates", "deadlock.buy_order, app.load_buy_raw"),
    ("/v1/analytics/item-flow-stats", "Item purchase paths", "deadlock.item_flow"),
    ("/v1/analytics/ability-order-stats", "Ability upgrade orders", "deadlock.ability_order"),
    ("/v1/assets/heroes", "Hero names and ids (heroes.json)", "deadlock.heroes"),
    ("/v1/assets/items", "Item names and ids (items.json)", "deadlock.items"),
    ("/v1/assets/ranks", "Rank tier names (ranks.json)", "deadlock.ranks"),
]

# Measured, not in the spec. Each was checked against the live API.
FACTS = [
    "`/v1/matches/metadata` filters to `match_mode=ranked,unranked` unless told otherwise, even "
    "when `match_ids` are named. A custom game asked for by id comes back **404 No matches found** "
    "without `match_mode=private_lobby`.",
    "No players come back from `/v1/matches/metadata` unless `include_player_info=true`.",
    "A player's `player_match_outcome` can also be `Penalized`, `PenalizedParty` or `NotScored` "
    "(`3`, `4`, `5`; `0` is invalid): no result. Across 21,698 cached matches `team` was only ever `Team0`/`Team1` "
    "and `winning_team` agreed with every player's own result.",
    "The two match endpoints encode the same facts differently (table below). Both number the "
    "sides the same way, so a winner never needs shifting to line up with a side.",
    "A 404 from `/v1/matches/metadata` means no matches matched, not a bad request.",
    "`order_by` takes a bare column; `order_direction` is separate. `\"match_id desc\"` is a 400.",
    "In both rank endpoints `rank` is the **tier** and `badge` is the badge (`tier*10 + subrank`, "
    "subranks 1-6). Badge 0 is unranked. Read `badge`.",
    "Responses are cached upstream for 5 minutes (`cache-control: max-age=300`).",
    "The API sits behind Cloudflare, which blocks Python's default user agent; send a real one.",
]


def get(path, **params):
    q = "&".join(f"{k}={v}" for k, v in params.items())
    return _fetch(f"{BASE}{path}" + (f"?{q}" if q else ""), 60, 2)


# ------------------------------------------------------------ the spec

def first_sentence(text, limit=160):
    text = " ".join((text or "").split())
    text = re.split(r"(?<=[.!?])\s", text, 1)[0]
    return text if len(text) <= limit else text[:limit - 1] + "…"


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


class Spec:
    def __init__(self, spec):
        self.spec = spec
        self.schemas = spec.get("components", {}).get("schemas", {})

    def resolve(self, s):
        """Follow $ref and merge allOf into one object schema."""
        while "$ref" in s:
            s = self.schemas[s["$ref"].split("/")[-1]]
        if "allOf" in s:
            props, req = {}, set()
            for part in s["allOf"]:
                part = self.resolve(part)
                props.update(part.get("properties") or {})
                req |= set(part.get("required") or [])
            return {"type": "object", "properties": props, "required": sorted(req)}
        return s

    def type_name(self, s):
        if "$ref" in s:
            return s["$ref"].split("/")[-1]
        for key in ("oneOf", "anyOf"):
            if key in s:
                return " or ".join(self.type_name(x) for x in s[key])
        t = s.get("type", "any")
        if isinstance(t, list):
            t = " or ".join(t)
        if "array" in t and "items" in s:
            t = t.replace("array", f"array of {self.type_name(s['items'])}")
        if s.get("enum"):
            t += " (" + ", ".join(f"`{e}`" for e in s["enum"]) + ")"
        return t

    def fields(self, s, depth=0, prefix=""):
        """Rows of (field, type, required, description), one level of nesting."""
        s = self.resolve(s)
        if s.get("type") == "array" and "items" in s:
            return self.fields(s["items"], depth, prefix + "[]." if prefix else "[].")
        rows, req = [], set(s.get("required") or [])
        for name, prop in (s.get("properties") or {}).items():
            rows.append((prefix + name, self.type_name(prop), name in req,
                         first_sentence(prop.get("description"))))
            inner = self.resolve(prop)
            if inner.get("type") == "array" and "items" in inner:
                inner = self.resolve(inner["items"])
            if depth == 0 and inner.get("properties"):
                rows += self.fields(inner, depth + 1, prefix + name + ".")
        return rows

    def op(self, path):
        return (self.spec["paths"].get(path) or {}).get("get")


def rate_limits(description):
    m = re.search(r"### Rate Limits:?\s*(.*?)(?=\n### |\Z)", description or "", re.S)
    return m.group(1).strip() if m else ""


def endpoint_section(spec, path, why, where):
    op = spec.op(path)
    out = [f"### `GET {path}`", "", f"{why}. Used by `{where}`.", ""]
    if not op:
        return out + ["**Not in the current spec.** Check whether it was removed.", ""]
    desc = (op.get("description") or "").strip()
    intro = re.split(r"\n### ", desc, 1)[0].strip()
    if intro:
        out += [first_sentence(intro, 400), ""]
    params = op.get("parameters") or []
    if params:
        out += ["| Parameter | In | Type | Default | Notes |", "|---|---|---|---|---|"]
        for p in params:
            s = p.get("schema") or {}
            default = s.get("default")
            out.append(f"| `{p['name']}` | {p['in']} | {cell(spec.type_name(s))} | "
                       f"{'' if default is None else f'`{default}`'} | "
                       f"{cell(first_sentence(p.get('description'), 220))} |")
        out.append("")
    content = ((op.get("responses") or {}).get("200") or {}).get("content") or {}
    schema = next(iter(content.values()), {}).get("schema") if content else None
    rows = spec.fields(schema) if schema else []
    if rows:
        top = spec.type_name(schema)
        out += [f"Response: {cell(top)}", "", "| Field | Type | Req | Notes |", "|---|---|---|---|"]
        out += [f"| `{f}` | {cell(t)} | {'yes' if r else ''} | {cell(d)} |" for f, t, r, d in rows]
        out.append("")
    elif schema:
        out += [f"Response: {cell(spec.type_name(schema))}. **The spec gives no fields**; "
                "see [Match metadata, as returned](#match-metadata-as-returned).", ""]
    limits = rate_limits(desc)
    if limits:
        out += ["Rate limits:", "", limits, ""]
    return out


def index_section(spec):
    out = ["## Every endpoint", "",
           "From the spec, by tag. Internal endpoints are left out.", ""]
    by_tag = {}
    for path, ops in spec.spec["paths"].items():
        for method, op in ops.items():
            if method not in ("get", "post"):
                continue
            tag = (op.get("tags") or ["Other"])[0]
            if tag == "Internal":
                continue
            by_tag.setdefault(tag, []).append((method.upper(), path, op.get("summary") or ""))
    for tag in sorted(by_tag):
        out += [f"### {tag}", ""]
        out += [f"- `{m} {p}`" + (f" — {s}" if s else "") for m, p, s in sorted(by_tag[tag], key=lambda r: r[1])]
        out.append("")
    return out


# ------------------------------------------------------------ live sample

def shape(node, path="", out=None):
    """{field path: set of type names} for every field in a JSON value."""
    out = {} if out is None else out
    if isinstance(node, dict):
        for k, v in node.items():
            shape(v, f"{path}.{k}" if path else k, out)
    elif isinstance(node, list):
        out.setdefault(path, set()).add("array")
        for v in node[:30]:
            shape(v, path + "[]", out)
    else:
        out.setdefault(path, set()).add({bool: "bool", int: "int", float: "float", str: "string",
                                         type(None): "null"}[type(node)])
    return out


def shape_table(title, data, keep):
    rows = sorted(shape(data).items())
    rows = [(p, t) for p, t in rows if p and keep(p)]
    out = [f"#### {title}", "", "| Field | Type |", "|---|---|"]
    out += [f"| `{p}` | {' or '.join(sorted(t))} |" for p, t in rows]
    return out + [""]


def sample_section(match_id):
    bulk = get("/v1/matches/metadata", match_ids=match_id, match_mode="private_lobby",
               game_mode="normal", include_info="true", include_player_info="true",
               include_player_items="true")
    single = get(f"/v1/matches/{match_id}/metadata", disable_steam="true")
    b, s = bulk[0], single["match_info"]
    ts = datetime.datetime.fromtimestamp(s["start_time"], datetime.timezone.utc)

    pairs = {}
    by_account = {p["account_id"]: p for p in s["players"]}
    for p in b["players"]:
        q = by_account.get(p["account_id"])
        if q:
            for key in ("team", "player_match_outcome"):
                pairs.setdefault(key, set()).add((p[key], q[key]))
    rows = [("`winning_team`", f"`{b['winning_team']!r}`", f"`{s['winning_team']!r}`"),
            ("`match_outcome`", f"`{b['match_outcome']!r}`", f"`{s['match_outcome']!r}`"),
            ("`match_mode`", f"`{b['match_mode']!r}`", f"`{s['match_mode']!r}`"),
            ("`game_mode`", f"`{b['game_mode']!r}`", f"`{s['game_mode']!r}`"),
            ("`start_time`", f"`{b['start_time']!r}` (UTC)", f"`{s['start_time']}` (Unix seconds = {ts:%Y-%m-%d %H:%M:%S} UTC)")]
    for key, seen in sorted(pairs.items()):
        for bulk_value, single_value in sorted(seen, key=lambda x: str(x[1])):
            rows.append((f"player `{key}`", f"`{bulk_value!r}`", f"`{single_value!r}`"))

    small = lambda p: p.count("[]") <= 2 and not re.search(r"(stats|damage_matrix|match_paths|death_details|pings|objectives|mid_boss|book_rewards|hero_data|ability_stats|tracked_stats|accolades|hero_xp_rewards|power_up_buffs|custom_user_stats|team_score|teams|street_brawl|extra_messages|watched_death|match_pauses)\b", p)
    out = ["## Match metadata, as returned", "",
           f"The spec types both match endpoints as a bare `object`. This is what match `{match_id}` "
           "(a custom game) actually returns. Field names are what the API sends today; "
           "anything not listed here should be treated as absent.", "",
           "### Same fact, two encodings", "",
           "| Field | `/v1/matches/metadata` | `/v1/matches/{id}/metadata` (under `match_info`) |",
           "|---|---|---|"]
    out += [f"| {a} | {bb} | {c} |" for a, bb, c in rows]
    out += ["",
            "So: side `Team0` is `0` and `Team1` is `1` in both, and `winning_team` uses the same "
            "numbering as the players' `team`. A player's outcome is `Win`/`Loss` or `1`/`2`. "
            "`match_outcome` is not which side won (`TeamWin` = `0` here); read `winning_team`.", ""]
    out += shape_table("`/v1/matches/metadata` (include_info, include_player_info, include_player_items)",
                       bulk, lambda p: True)
    out += shape_table("`/v1/matches/{id}/metadata` (big sub-trees left out)", single, small)
    return out


# ------------------------------------------------------------ the file

def build(match_id):
    spec = Spec(get("/openapi.json"))
    info = spec.spec.get("info", {})
    today = datetime.date.today().isoformat()
    out = ["# Deadlock API reference", "",
           f"Generated {today} by `api_reference.py` from {BASE}/openapi.json "
           f"(spec version {info.get('version', '?')}) and one live match. Re-run it after an API "
           "change and read the diff. Docs site: <https://api.deadlock-api.com/docs>.", "",
           "Read this instead of guessing field names: when a field here disagrees with the code, "
           "the code is the one to fix.", "",
           "## Measured facts the spec doesn't say", ""]
    out += [f"- {f}" for f in FACTS] + [""]
    out += sample_section(match_id)
    out += ["## Endpoints this project uses", ""]
    for path, why, where in USED:
        out += endpoint_section(spec, path, why, where)
    out += index_section(spec)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out).rstrip() + "\n")
    return OUT


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--match", type=int, default=SAMPLE_MATCH, help="a custom game's match id")
    args = ap.parse_args(argv)
    print("wrote", build(args.match))


if __name__ == "__main__":
    main()
