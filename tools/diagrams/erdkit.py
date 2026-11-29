import sys, random
from lib import Scene, to_obsidian_md, to_svg, check, CW, LH

random.seed(6)
s = Scene()
rel_labels = []
CARDS = []

FOCUS_FILL, FOCUS_STROKE = "#dbeafe", "#1e40af"
CTX_FILL, CTX_STROKE = "#ffffff", "#1e1e1e"
SUB_FILL = "#f5f9ff"
GREY = "#4b5563"
BLACK = "#1e1e1e"


def tw(t, size):
    return max(len(l) for l in t.split("\n")) * size * CW


PAD = 16
GAP = 22


def _cols(rows):
    """rows: (mark, column, type, keys). Returns three column strings and their widths."""
    c1 = "\n".join(f"{m}  {n}" for m, n, _, _ in rows)
    c2 = "\n".join(ty for _, _, ty, _ in rows)
    c3 = "\n".join(k for _, _, _, k in rows)
    w1 = tw(c1, 16); w2 = tw(c2, 16); w3 = tw(c3, 16) if c3.strip() else 0
    return c1, c2, c3, w1, w2, w3


def measure(rows, footer=None, extra_h=0, title="", api="", min_w=0):
    c1, c2, c3, w1, w2, w3 = _cols(rows) if rows else ("", "", "", 0, 0, 0)
    w = max(min_w, tw(title, 22) + 2 * PAD, tw(api, 16) + 2 * PAD,
            w1 + w2 + w3 + 2 * GAP + 2 * PAD, (tw(footer, 14) + 2 * PAD) if footer else 0)
    h = PAD + 22 * LH + 20 + 10 + len(rows) * 16 * LH + extra_h
    if footer:
        h += 12 + (footer.count("\n") + 1) * 14 * LH
    return w, h + 14


def card(name, x, y, title, api, rows, footer=None, kind="focus", w=None, extra_h=0, min_h=0):
    """Salesforce-style card: logical name, table name, then every column with type and keys."""
    mw, mh = measure(rows, footer, extra_h, title, api)
    w = max(w or 0, mw); h = max(mh, min_h)
    g = [f"g_{name}"]
    fill, stroke = (FOCUS_FILL, FOCUS_STROKE) if kind == "focus" else (CTX_FILL, CTX_STROKE)
    rect = s.rect(x, y, w, h, fill=fill, stroke=stroke, sw=2, groups=g)
    cy = y + PAD
    s.text(x + PAD, cy, title, 22, BLACK, groups=g); cy += 22 * LH + 2
    s.text(x + PAD, cy, api, 16, GREY, groups=g); cy += 20 + 10
    if rows:
        c1, c2, c3, w1, w2, w3 = _cols(rows)
        s.text(x + PAD, cy, c1, 16, BLACK, groups=g)
        s.text(x + PAD + w1 + GAP, cy, c2, 16, GREY, groups=g)
        if c3.strip():
            s.text(x + PAD + w1 + GAP + w2 + GAP, cy, c3, 16, FOCUS_STROKE if kind == "focus" else BLACK, groups=g)
    cy += len(rows) * 16 * LH
    body_bottom = cy
    if footer:
        fl = footer.count("\n") + 1
        fy = y + h - 14 - fl * 14 * LH
        s.line([(x + 10, fy - 8), (x + w - 10, fy - 8)], stroke=stroke, sw=1, groups=g)
        s.text(x + PAD, fy, footer, 14, GREY, groups=g)
    s.boxes[name] = (x, y, w, h, None)
    d = dict(x=x, y=y, w=w, h=h, r=x + w, b=y + h, cx=x + w / 2, body=body_bottom, g=g, rect=rect)
    CARDS.append(d)
    return d


def subtype(name, parent, x, y, w, h, title, when, rows):
    g = parent["g"]
    rect = s.rect(x, y, w, h, fill=SUB_FILL, stroke=FOCUS_STROKE, style="dotted", sw=2, groups=g)
    s.text(x + 12, y + 10, title, 18, BLACK, groups=g)
    s.text(x + 12, y + 10 + 18 * LH + 2, when, 14, GREY, groups=g)
    if rows:
        c1, c2, c3, w1, w2, w3 = _cols(rows)
        ry = y + 10 + 18 * LH + 2 + 14 * LH + 8
        s.text(x + 12, ry, c1, 16, BLACK, groups=g)
        s.text(x + 12 + w1 + GAP, ry, c2, 16, GREY, groups=g)
        s.text(x + 12 + w1 + GAP + w2 + GAP, ry, c3, 16, FOCUS_STROKE, groups=g)
    s.boxes[name] = (x, y, w, h, "sub")
    d = dict(x=x, y=y, w=w, h=h, r=x + w, b=y + h, cx=x + w / 2, rect=rect)
    CARDS.append(d)
    return d


def sub_size(rows, title, when):
    if rows:
        c1, c2, c3, w1, w2, w3 = _cols(rows)
        rw = w1 + w2 + w3 + 2 * GAP
    else:
        rw = 0
    w = max(rw, tw(title, 18), tw(when, 14)) + 24
    h = 10 + 18 * LH + 2 + 14 * LH + 8 + len(rows) * 16 * LH + 12
    return w, h


# ---------- markers (Salesforce data-model notation) ----------
def _n(d):
    return (-d[1], d[0])


def _pt(p, d, k, n=(0, 0), m=0):
    return (p[0] - d[0] * k + n[0] * m, p[1] - d[1] * k + n[1] * m)


HEAD = {"md": "diamond", "one1": "cardinality_exactly_one", "one0": "cardinality_zero_or_one",
        "many0": "cardinality_zero_or_many", "many1": "cardinality_one_or_many"}


def marker(p, d, kind, color, g):
    """Preview-only drawing of a native arrowhead, so the SVG check shows the notation."""
    before = len(s.els)
    _marker(p, d, kind, color, g)
    for e in s.els[before:]:
        e["_preview"] = True


def _marker(p, d, kind, color, g):
    """p = point on the card edge, d = unit direction of travel INTO the card."""
    n = _n(d)

    def bar(k):
        s.line([_pt(p, d, k, n, 9), _pt(p, d, k, n, -9)], stroke=color, sw=2, groups=g)

    def circ(k):
        c = _pt(p, d, k)
        s.ellipse(c[0], c[1], 5, fill="#ffffff", stroke=color, sw=2, groups=g)

    def crow():
        apex = _pt(p, d, 16)
        for m in (9, 0, -9):
            s.line([apex, _pt(p, d, 0, n, m)], stroke=color, sw=2, groups=g)

    if kind == "many0":
        crow(); circ(27)
    elif kind == "many1":
        crow(); bar(22)
    elif kind == "one1":
        bar(8); bar(15)
    elif kind == "one0":
        bar(8); circ(21)
    elif kind == "md":
        c = _pt(p, d, 12)
        w, h = (22, 13) if d[1] == 0 else (13, 22)
        s.diamond(c[0], c[1], w, h, fill=color, stroke=color, sw=1, groups=g)
    else:
        raise ValueError(kind)


def unit(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = (dx * dx + dy * dy) ** 0.5
    return (round(dx / L), round(dy / L))


def rel_label(x, y, t):
    e = s.text(x, y, t, 14, GREY, check=False)
    rel_labels.append((t, (e["x"], e["y"], e["width"], e["height"])))
    s.labels.append((t, (e["x"], e["y"], e["width"], e["height"])))


def place_label(p, d_out, t, side):
    """Label near an end. d_out = direction away from the card along the line."""
    w, h = tw(t, 14), 14 * LH
    k = 36
    if d_out[1] == 0:  # horizontal
        x = p[0] + k if d_out[0] > 0 else p[0] - k - w
        y = p[1] - h - 4 if side == "a" else p[1] + 4
    else:
        y = p[1] + k if d_out[1] > 0 else p[1] - k - h
        x = p[0] + 8 if side == "a" else p[0] - 8 - w
    rel_label(x, y, t)


def _bind(el, p):
    r = el
    fp = [round((p[0] - r["x"]) / r["width"], 4), round((p[1] - r["y"]) / r["height"], 4)]
    return {"elementId": r["id"], "mode": "orbit", "fixedPoint": fp}


def _card_at(p):
    """Smallest card whose outline passes through p."""
    hits = []
    for c in CARDS:
        on_v = abs(p[0] - c["x"]) < 1 or abs(p[0] - c["r"]) < 1
        on_h = abs(p[1] - c["y"]) < 1 or abs(p[1] - c["b"]) < 1
        inside = c["x"] - 1 <= p[0] <= c["r"] + 1 and c["y"] - 1 <= p[1] <= c["b"] + 1
        if inside and (on_v or on_h):
            hits.append(c)
    assert hits, f"no card at {p}"
    return min(hits, key=lambda c: c["w"] * c["h"])


def connector(pts, pk, ck, color, start_rect, end_rect, groups=()):
    """Native Excalidraw elbow arrow, bound to both cards, with ERD arrowheads."""
    a = s.line(pts, arrow=True, stroke=color, sw=2, groups=groups)
    a.update({"elbowed": True, "fixedSegments": None, "startIsSpecial": None, "endIsSpecial": None,
              "roundness": None, "startArrowhead": HEAD[pk] if pk else None,
              "endArrowhead": HEAD[ck] if ck else None,
              "startBinding": _bind(start_rect, pts[0]) if start_rect else None,
              "endBinding": _bind(end_rect, pts[-1]) if end_rect else None})
    for r in {id(x): x for x in (start_rect, end_rect) if x}.values():
        r["boundElements"] = (r["boundElements"] or []) + [{"id": a["id"], "type": "arrow"}]
    return a


def rel(name, pts, pk, ck, color, plab, clab, owners, swap_sides=False, elbow_label=False,
        parent=None, child=None):
    g = []
    parent = parent or _card_at(pts[0])
    child = child or _card_at(pts[-1])
    connector(pts, pk, ck, color, parent["rect"], child["rect"])
    for a, b in zip(pts, pts[1:]):
        s.segments.append((name, a, b, owners))
    d_parent = unit(pts[1], pts[0])
    d_child = unit(pts[-2], pts[-1])
    marker(pts[0], d_parent, pk, color, g)
    marker(pts[-1], d_child, ck, color, g)
    a, b = ("b", "a") if swap_sides else ("a", "b")
    if elbow_label:
        rel_label(pts[1][0] + 14, pts[1][1] - 14 * LH - 4, plab)
    else:
        place_label(pts[0], (-d_parent[0], -d_parent[1]), plab, a)
    place_label(pts[-1], (-d_child[0], -d_child[1]), clab, b)


def loop(name, box, y1, y2, pk, ck, color, text, reach=64):
    g = []
    R = box["r"]
    connector([(R, y1), (R + reach, y1), (R + reach, y2), (R, y2)], pk, ck, color,
              box["rect"], box["rect"])
    marker((R, y1), (-1, 0), pk, color, g)
    marker((R, y2), (-1, 0), ck, color, g)
    s.labels.append((name + " loop", (R, y1 - 6, reach, y2 - y1 + 12)))
    rel_label(R + reach + 10, (y1 + y2) / 2 - 14 * LH, text)



TOP = 0
ROW = 520
PK, N = "PK", "null"

R_USER = [("#", "id", "text", "PK"), ("•", "name", "text", ""), ("#", "email", "text", "UK"),
          ("•", "email_verified", "boolean", ""), ("•", "image", "text", N),
          ("•", "created_at", "timestamptz", ""), ("•", "updated_at", "timestamptz", ""),
          ("•", "is_site_admin", "boolean", "")]
R_CAMPAIGN = [("#", "id", "bigint", PK), ("•", "name", "text", ""),
              ("•", "created_by_user_id", "text", "FK user"), ("•", "created_at", "timestamptz", "")]
R_MEMBER = [("#", "id", "bigint", PK), ("#", "campaign_id", "bigint", "FK campaign · UK"),
            ("#", "user_id", "text", "FK user · UK"), ("•", "role", "member_role", ""),
            ("•", "joined_at", "timestamptz", "")]
R_CONTENT = [("#", "id", "text", "PK · the pack _id"), ("•", "type", "text", ""),
             ("•", "source", "text", ""), ("•", "data", "jsonb", "")]
R_CHARACTER = [("#", "id", "bigint", PK), ("•", "campaign_id", "bigint", "FK campaign"),
               ("•", "owner_member_id", "bigint", "FK member · null"), ("•", "name", "text", ""),
               ("•", "details", "jsonb", ""), ("•", "status", "text", ""),
               ("•", "xp", "integer", ""), ("•", "destiny_fulfilled", "boolean", ""),
               ("•", "cp", "integer", ""), ("•", "sp", "integer", ""), ("•", "ep", "integer", ""),
               ("•", "gp", "integer", ""), ("•", "pp", "integer", ""),
               ("•", "version", "bigint", ""), ("•", "created_at", "timestamptz", ""),
               ("•", "updated_at", "timestamptz", "")]
R_BUILD_STEP = [("#", "id", "bigint", PK), ("#", "character_id", "bigint", "FK character · UK"),
                ("#", "step_number", "smallint", "UK"), ("•", "active", "boolean", ""),
                ("•", "created_by_user_id", "text", "FK user"),
                ("•", "created_at", "timestamptz", "")]
R_LEVEL = [("•", "class_content_id", "text", "FK content"), ("•", "hp_method", "text", ""),
           ("•", "hp_roll", "smallint", N)]
R_BUILD_CHOICE = [("#", "id", "bigint", PK), ("#", "build_step_id", "bigint", "FK build_step · UK"),
                  ("•", "parent_build_choice_id", "bigint", "FK build_choice · null"),
                  ("#", "source_content_id", "text", "FK content · UK"), ("#", "grant_id", "text", "UK"),
                  ("•", "selection", "jsonb", ""), ("•", "created_at", "timestamptz", "")]
R_INVENTORY = [("#", "id", "bigint", PK), ("•", "character_id", "bigint", "FK character"),
               ("•", "content_id", "text", "FK content"),
               ("•", "container_item_id", "bigint", "FK inventory_item · null"),
               ("•", "granted_by_build_choice_id", "bigint", "FK build_choice · null · cascade"),
               ("•", "quantity", "integer", ""), ("•", "equipped", "boolean", ""),
               ("•", "attuned", "boolean", ""), ("•", "notes", "text", N)]
R_PLAY = [("#", "character_id", "bigint", "PK · FK character"), ("•", "hp_current", "integer", ""),
          ("•", "hp_temp", "integer", ""), ("•", "spent", "jsonb", ""),
          ("•", "other", "jsonb", ""), ("•", "updated_at", "timestamptz", "")]
R_OVERRIDE = [("#", "id", "bigint", PK), ("•", "character_id", "bigint", "FK character"),
              ("•", "kind", "text", ""), ("•", "target_key", "text", N), ("•", "value", "numeric", N),
              ("•", "build_choice_id", "bigint", "FK build_choice · null · cascade"),
              ("•", "content_id", "text", "FK content · null"), ("•", "reason", "text", ""),
              ("•", "created_by_user_id", "text", "FK user"), ("•", "created_at", "timestamptz", ""),
              ("•", "updated_at", "timestamptz", "")]
R_CLOG = [("#", "id", "bigint", PK), ("•", "character_id", "bigint", "FK character"),
          ("•", "actor_user_id", "text", "FK user"), ("•", "kind", "text", ""),
          ("•", "by_gm", "boolean", ""), ("•", "summary", "jsonb", ""), ("•", "at", "timestamptz", "")]
R_CSRC = [("#", "id", "bigint", PK), ("•", "character_id", "bigint", "FK character"),
          ("#", "world_id", "text", "UK"), ("#", "actor_uuid", "text", "UK"),
          ("•", "first_seen_at", "timestamptz", "")]

OWN_AUTH = "Owned by the Authorization\nand permissions ticket"
R_SPELLBOOK = [("#", "id", "bigint", PK), ("•", "character_id", "bigint", "FK character"),
               ("•", "source_content_id", "text", "FK content"), ("•", "name", "text", "")]
R_SPELLBOOK_SPELL = [("#", "id", "bigint", PK), ("#", "spellbook_id", "bigint", "FK spellbook · UK"),
                     ("#", "spell_content_id", "text", "FK content · UK"),
                     ("•", "prepared_state", "text", ""),
                     ("•", "added_by_build_choice_id", "bigint", "FK build_choice · null · cascade"),
                     ("•", "added_by_build_step_id", "bigint", "FK build_step · null · cascade")]
R_EFFECT = [("#", "id", "bigint", PK), ("•", "character_id", "bigint", "FK character"),
            ("•", "source_content_id", "text", "FK content · null"),
            ("•", "source_character_id", "bigint", "FK character · null"),
            ("•", "label", "text", N), ("•", "changes", "jsonb", N),
            ("•", "concentration", "boolean", ""), ("•", "duration", "text", ""),
            ("•", "applied_at", "timestamptz", ""), ("•", "applied_by_user_id", "text", "FK user")]


def finish(out, title, desc, HY, HH=420, allow=()):
    bottom = max(b[1] + b[3] for b in s.boxes.values())
    X0 = min(e["x"] for e in s.els) - 60
    X1 = max(e["x"] + e["width"] for e in s.els) + 40
    assert HH >= 0.1 * (bottom - HY)
    s.rect(X0, HY, X1 - X0, HH, round_=False, fill="#f3f4f6", stroke="#9ca3af", sw=1)
    s.text(X0 + 30, HY + 28, title, 28, "#1e40af")
    s.text(X0 + 30, HY + 80, desc, 18, BLACK)
    KX, KY = X0 + max(1000, tw(title, 28) + 100, tw(desc, 18) + 100), HY + 28
    s.text(KX, KY, "Key", 22, BLACK)
    row = KY + 44
    def swatch(x, y, fill, stroke, style, label):
        s.rect(x, y, 56, 34, fill=fill, stroke=stroke, style=style, sw=2)
        s.text(x + 68, y + 6, label, 16, BLACK)
    swatch(KX, row, FOCUS_FILL, FOCUS_STROKE, "solid", "Table in this model")
    swatch(KX + 400, row, CTX_FILL, CTX_STROKE, "solid", "Owned by another ticket")
    swatch(KX + 830, row, SUB_FILL, FOCUS_STROKE, "dotted", "Subtype: same table,\ntold apart by step number")
    row += 62
    def keyline(x, y, color, kp, kc, label, w=110):
        connector([(x, y), (x + w, y)], kp, kc, color, None, None)
        if kp: marker((x, y), (-1, 0), kp, color, [])
        if kc: marker((x + w, y), (1, 0), kc, color, [])
        s.text(x + w + 14, y - 11, label, 16, BLACK)
    keyline(KX, row + 10, FOCUS_STROKE, None, None, "Relationship in this model")
    keyline(KX + 400, row + 10, BLACK, None, None, "Relationship owned elsewhere")
    keyline(KX + 830, row + 10, FOCUS_STROKE, "md", None, "Master-detail: children deleted\nwith the parent, CASCADE")
    row += 62
    keyline(KX, row + 10, FOCUS_STROKE, None, "many0", "zero or more")
    keyline(KX + 400, row + 10, FOCUS_STROKE, None, "many1", "one or more")
    keyline(KX + 830, row + 10, FOCUS_STROKE, None, "one1", "exactly one")
    keyline(KX + 1260, row + 10, FOCUS_STROKE, None, "one0", "zero or one")
    row += 50
    s.text(KX, row,
           "No diamond: lookup. RESTRICT blocks deleting the parent; SET NULL clears the pointer.\n"
           "#  identifies the row        •  other column        Line looping back to its own card: relates to itself\n"
           "PK primary key  ·  FK foreign key to the named table  ·  UK part of a unique key  ·  null: may be empty\n"
           "cascade on a lookup: the row is deleted with that parent, though it may also have none\n"
           "Lines to User from created_by, set_by, applied_by and actor columns are not drawn, like Salesforce CreatedBy.\n"
           "A table may appear on more than one diagram; each diagram shows every column.", 16, BLACK)
    problems = check(s)
    for t, lb in rel_labels:
        for bn, bv in s.boxes.items():
            x, y, w, h, _ = bv
            if (t, bn) in allow:
                continue
            if not (lb[0] + lb[2] <= x or x + w <= lb[0] or lb[1] + lb[3] <= y or y + h <= lb[1]):
                problems.append(f"label {t!r} on card {bn}")
    open(out + ".md", "w").write(to_obsidian_md(s))
    open(out + ".svg", "w").write(to_svg(s))
    print(out, "\n".join(problems) or "no problems", "| elements", len(s.els))
