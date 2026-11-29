import sys
from erdkit import *

GAP_X = 80
character = card("character", 0, TOP, "Character", "character", R_CHARACTER)
cb = character["b"]
CR = cb + 260

play = card("play_state", 0, CR, "Play state", "play_state", R_PLAY,
            "Columns provisional: Concurrent\nedits and live play state ticket")
clog = card("change_log", play["r"] + GAP_X, CR, "Change log entry", "change_log", R_CLOG)
csrc = card("character_source", clog["r"] + GAP_X, CR, "Character source", "character_source", R_CSRC)
effect = card("active_effect", csrc["r"] + GAP_X, CR, "Active effect", "active_effect", R_EFFECT,
              "Columns provisional: Concurrent\nedits and live play state ticket")
override = card("override", effect["r"] + 260, CR, "Override", "override", R_OVERRIDE)

content = card("content", effect["x"], TOP, "Content item", "content", R_CONTENT,
               "Placeholder. Owned by the\nContent library model ticket", "ctx", w=effect["w"])
build_choice = card("build_choice", override["x"], TOP, "Build choice", "build_choice", R_BUILD_CHOICE,
                    "Also on diagram 1 of 2: Build")

B = FOCUS_STROKE
R = character["r"]
rel("character_play", [(play["x"] + 70, cb), (play["x"] + 70, play["y"])], "md", "one1", B,
    "currently at", "state of", {"character", "play_state"})
# farthest child turns highest, starts furthest right
elbows = [
    ("character_override", override, override["x"] + 70, R - 30, cb + 40, "md", "excepted by", "applies to"),
    ("character_effect_caster", effect, effect["x"] + 150, R - 75, cb + 80, "one0", "casts", "cast by"),
    ("character_effect", effect, effect["x"] + 60, R - 120, cb + 120, "md", "affected by", "affects"),
    ("character_csource", csrc, csrc["x"] + 70, R - 165, cb + 160, "md", "known in Foundry as", "identifies"),
    ("character_change_log", clog, clog["x"] + 70, R - 210, cb + 200, "md", "history", "records change to"),
]
for name, box, ex, sx, turn, pk, plab, clab in elbows:
    rel(name, [(sx, cb), (sx, turn), (ex, turn), (ex, box["y"])], pk, "many0", B, plab, clab,
        {"character", box and [k for k, v in s.boxes.items() if v[0] == box["x"] and v[1] == box["y"]][0]},
        elbow_label=True)
cx = effect["r"] - 60
rel("content_effect", [(cx, content["b"]), (cx, effect["y"])], "one0", "many0", B, "applied as", "comes from",
    {"content", "active_effect"})
ox = override["r"] - 60
rel("build_choice_override", [(ox, build_choice["b"]), (ox, override["y"])], "one0", "many0", B, "excused by",
    "excuses", {"build_choice", "override"})
gx = (content["r"] + override["x"]) // 2
oy = override["y"] + 150
rel("content_override", [(content["r"], content["b"] - 20), (gx, content["b"] - 20), (gx, oy),
                         (override["x"], oy)],
    "one0", "many0", B, "stood in for by", "stands in for", {"content", "override"})

finish(sys.argv[1], "A5E Party Sheets  ·  Character write model  ·  2 of 2: Play and records",
       "What changes at the table, the GM's standing rulings, and the history of\n"
       "changes: play state, active effects such as Bless or a condition, Overrides,\n"
       "the change log, and the slot for a future Foundry integration.\n"
       "\n"
       "Decided on the Character write model ticket, 2026-11-28, ADR 0003. Override columns\n"
       "settled on the Rules enforcement and overrides ticket, ADR 0004. Living schema.\n"
       "Notation: Salesforce Architects data model notation.\n"
       "Read parents above or left of children.\n"
       "Diagram 1 of 2: Build.", HY=-490)
