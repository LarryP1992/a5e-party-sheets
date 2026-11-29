import sys
from erdkit import *

# ---------- cards ----------
campaign_w, _ = measure(R_CAMPAIGN, OWN_AUTH, 0, "Campaign", "campaign")
member = card("member", campaign_w + 170, ROW, "Member", "member", R_MEMBER, OWN_AUTH, "ctx")
user = card("user", member["x"], TOP, "User", "user", R_USER, "Owned by Better Auth", "ctx", w=member["w"])
campaign = card("campaign", 0, ROW, "Campaign", "campaign", R_CAMPAIGN, OWN_AUTH, "ctx",
                min_h=member["h"] + 150)

CH_X = member["r"] + 160
ch_w, ch_h = measure(R_CHARACTER, None, 0, "Character", "character")
CH_R = CH_X + ch_w
BS_X = CH_R + 330

creation_size = sub_size([], "Creation step", "when step_number is 0")
level_size = sub_size(R_LEVEL, "Level step", "when step_number is 1 to 20")
sub_h = max(creation_size[1], level_size[1])
bs_w, bs_h = measure(R_BUILD_STEP, None, sub_h + 24, "Build step", "build_step")
bs_w = max(bs_w + 90, creation_size[0] + level_size[0] + 16 * 3)
BS_R = BS_X + bs_w
BC_X = BS_R + 260
bc_w, bc_h = measure(R_BUILD_CHOICE, None, 0, "Build choice", "build_choice")
INV_X = BC_X + 260
INV_Y = ROW + max(bs_h, bc_h) + 70
inv_w, inv_h = measure(R_INVENTORY, None, 0, "Inventory item", "inventory_item")
SB_Y = INV_Y + inv_h + 150
sb_w, sb_h = measure(R_SPELLBOOK, None, 0, "Spellbook", "spellbook")
SB_X = CH_R + 150
SS_X = max(BS_R - 160, SB_X + sb_w + 170)

character = card("character", CH_X, ROW, "Character", "character", R_CHARACTER,
                 min_h=SB_Y + 120 - ROW)
build_step = card("build_step", BS_X, ROW, "Build step", "build_step", R_BUILD_STEP,
                  w=bs_w, extra_h=sub_h + 24)
sy = build_step["body"] + 14
creation = subtype("creation", build_step, BS_X + 16, sy, creation_size[0], sub_h, "Creation step",
                   "when step_number is 0", [])
level = subtype("level", build_step, build_step["r"] - 16 - level_size[0], sy, level_size[0], sub_h,
                "Level step", "when step_number is 1 to 20", R_LEVEL)
build_choice = card("build_choice", BC_X, ROW, "Build choice", "build_choice", R_BUILD_CHOICE)
inventory = card("inventory_item", INV_X, INV_Y, "Inventory item", "inventory_item", R_INVENTORY)
spellbook = card("spellbook", SB_X, SB_Y, "Spellbook", "spellbook", R_SPELLBOOK)
ss_w, _ = measure(R_SPELLBOOK_SPELL, None, 0, "Spellbook spell", "spellbook_spell")
spell = card("spellbook_spell", SS_X, SB_Y, "Spellbook spell", "spellbook_spell", R_SPELLBOOK_SPELL,
             w=max(ss_w, BC_X + 110 - SS_X))
content = card("content", SB_X, TOP, "Content item", "content", R_CONTENT,
               "Placeholder. Owned by the\nContent library model ticket", "ctx",
               w=max(inventory["r"], build_choice["r"] + 260) - SB_X + 40)

# ---------- relationships ----------
B = FOCUS_STROKE
ux = user["x"] + 90
rel("user_member", [(ux, user["b"]), (ux, member["y"])], "md", "many0", BLACK, "joins as", "is", {"user", "member"})
my = member["y"] + 50
rel("campaign_member", [(campaign["r"], my), (member["x"], my)], "md", "many0", BLACK, "has", "belongs to",
    {"campaign", "member"})
rel("member_character", [(member["r"], my), (character["x"], my)], "one0", "many0", B, "owns", "owned by",
    {"member", "character"})
cy2 = member["b"] + 75
rel("campaign_character", [(campaign["r"], cy2), (character["x"], cy2)], "one1", "many0", B, "contains",
    "played in", {"campaign", "character"})
by = ROW + 60
rel("character_build_step", [(character["r"], by), (build_step["x"], by)], "md", "many1", B, "built from",
    "part of", {"character", "build_step"})
rel("build_step_build_choice", [(build_step["r"], by), (build_choice["x"], by)], "md", "many0", B, "records",
    "made at", {"build_step", "build_choice"})
lx = level["r"] - 46
rel("content_level", [(lx, content["b"]), (lx, level["y"])], "one1", "many0", B, "class taken in", "advances",
    {"content", "level", "build_step"})
bcx = build_choice["x"] + 46
rel("content_build_choice", [(bcx, content["b"]), (bcx, build_choice["y"])], "one1", "many0", B,
    "offers grant to", "answers", {"content", "build_choice"})
ix = inventory["r"] - 34
rel("content_inventory", [(ix, content["b"]), (ix, inventory["y"])], "one1", "many0", B, "is held as", "is a",
    {"content", "inventory_item"})
gx = inventory["x"] + 46
rel("build_choice_inventory", [(gx, build_choice["b"]), (gx, inventory["y"])], "one0", "many0", B,
    "hands over", "granted by", {"build_choice", "inventory_item"}, swap_sides=True)
iy = inventory["y"] + 44
rel("character_inventory", [(character["r"], iy), (inventory["x"], iy)], "md", "many0", B, "carries",
    "carried by", {"character", "inventory_item"})
# spellbook
sbx = spellbook["x"] + 46
rel("content_spellbook", [(sbx, content["b"]), (sbx, spellbook["y"])], "one1", "many0", B,
    "grants casting to", "casts through", {"content", "spellbook"})
sby = spellbook["y"] + 60
rel("character_spellbook", [(character["r"], sby), (spellbook["x"], sby)], "md", "many0", B, "keeps",
    "kept by", {"character", "spellbook"})
rel("spellbook_spell", [(spellbook["r"], sby), (spell["x"], sby)], "md", "many0", B, "holds", "held in",
    {"spellbook", "spellbook_spell"})
stx = build_step["r"] - 60
rel("build_step_spell", [(stx, build_step["b"]), (stx, spell["y"])], "one0", "many0", B,
    "always grants", "granted at", {"build_step", "spellbook_spell"})
ctx_ = build_step["r"] + 130
rel("content_spell", [(ctx_, content["b"]), (ctx_, spell["y"])], "one1", "many0", B, "is entered as", "is a",
    {"content", "spellbook_spell"})
chx = build_choice["x"] + 100
rel("build_choice_spell", [(chx, build_choice["b"]), (chx, spell["y"])], "one0", "many0", B, "learns",
    "learned by", {"build_choice", "spellbook_spell"})

loop("choice_subchoice", build_choice, build_choice["y"] + 40, build_choice["y"] + 120, "md", "many0", B,
     "brings\nbrought by")
loop("inventory_container", inventory, inventory["y"] + 130, inventory["y"] + 210, "one0", "many0", B,
     "contains\ninside")

finish(sys.argv[1], "A5E Party Sheets  ·  Character write model  ·  1 of 2: Build",
       "How a Character's build is stored: its levels, the choices made at each,\n"
       "the items it carries and the spells in its spellbooks.\n"
       "The build stores choices; every number on the Sheet is derived from them.\n"
       "\n"
       "Decided on the Character write model ticket, 2026-11-28, ADR 0003. Living schema.\n"
       "Notation: Salesforce Architects data model notation.\n"
       "Read parents above or left of children.\n"
       "Diagram 2 of 2: Play and records.", HY=-490,
       allow={("advances", "build_step")})
