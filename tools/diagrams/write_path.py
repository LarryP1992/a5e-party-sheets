import sys, random
from lib import Scene, to_obsidian_md, to_svg, check, CW, LH

random.seed(7)
s = Scene()
BLACK, GREY, BLUE = "#1e1e1e", "#4b5563", "#1e40af"


def tw(t, size):
    return max(len(l) for l in t.split("\n")) * size * CW


def region(x, y, w, h, color, label):
    s.rect(x, y, w, h, round_=False, fill=color, stroke="#9ca3af", sw=1, opacity=30)
    s.text(x + 16, y + 12, label, 20, BLACK)


def card(name, x, y, w, h, title, body):
    g = [f"g_{name}"]
    s.rect(x, y, w, h, fill="#ffffff", stroke=BLACK, sw=2, groups=g)
    s.text(x + 16, y + 14, title, 22, BLACK, groups=g)
    s.text(x + 16, y + 14 + 22 * LH + 10, body, 16, BLACK, groups=g)
    s.boxes[name] = (x, y, w, h, None)
    return dict(x=x, y=y, w=w, h=h, r=x + w, b=y + h)


def callout(x, y, n):
    s.ellipse(x, y, 14, fill=BLUE, stroke=BLUE, sw=1)
    s.text(x - 4.5, y - 10, str(n), 16, "#ffffff", check=False)


def arrow(name, pts, label, n, dashed=False, lab_at=0, above=True, owners=()):
    s.line(pts, arrow=True, stroke=BLUE, sw=2, style="dashed" if dashed else "solid")
    for a, b in zip(pts, pts[1:]):
        s.segments.append((name, a, b, set(owners)))
    (ax, ay), (bx, by) = pts[lab_at], pts[lab_at + 1]
    if ay == by:
        mx = (ax + bx) / 2
        callout(mx, ay, n)
        w = tw(label, 14)
        lines = label.count("\n") + 1
        y = ay - 22 - lines * 14 * LH if above else ay + 22
        s.text(mx - w / 2, y, label, 14, GREY)
    else:
        my = (ay + by) / 2
        callout(ax, my, n)
        s.text(ax + 24, my - 9, label, 14, GREY)


# ---------- regions ----------
TOP = 0
region(0, TOP, 420, 830, "#dbe4ff", "Browser")
region(480, TOP, 1000, 830, "#e5dbff", "Server: one always-on app process")
region(1540, TOP, 420, 830, "#d3f9d8", "Database")

A = card("sheet", 30, 70, 360, 170, "Sheet making the change",
         "Player or GM submits a form:\nlevel up, roll back, take\ndamage, equip, set an override")
B = card("form", 520, 70, 300, 170, "Form action",
         "SvelteKit server code.\nReads the form and\nthe signed-in User")
C = card("service", 900, 40, 540, 250, "Service function, one per operation",
         "a  Open a transaction\n"
         "b  Check permission: owner or GM\n"
         "c  Validate: Zod for the shape,\n"
         "    rules engine for legality\n"
         "d  Write choice or state rows\n"
         "e  Version plus 1; add a log row,\n"
         "    except for play state\n"
         "f  Commit: all or nothing")
G = card("db", 1570, 70, 360, 480, "PostgreSQL",
         "Rows one save may write:\n"
         "• character: version, details\n"
         "• build_step\n"
         "• build_choice\n"
         "• play_state\n"
         "• inventory_item\n"
         "• spellbook, spellbook_spell\n"
         "• active_effect\n"
         "• override\n"
         "• change_log\n"
         "\n"
         "Never a derived value:\n"
         "no AC, HP max, slot max\n"
         "or modifiers")
D = card("broadcast", 560, 560, 300, 170, "Broadcaster",
         "Same app process.\nRuns only after commit.\nSends characterId\nand version")
F = card("open", 30, 560, 360, 230, "Every open Sheet",
         "Sender included.\nHears the event, compares\nthe version, then asks\nfor fresh data.\n\nShows only numbers the\nrules engine computed")
E = card("load", 960, 560, 490, 230, "Load function and rules engine",
         "Reads the Character's rows\nand the content they point at.\nThe rules engine computes\nevery number on the Sheet:\nAC, HP max, slots, DCs.\nSends the computed Sheet back")

# ---------- arrows ----------
y1 = 155
arrow("a1", [(A["r"], y1), (B["x"], y1)], "form post", 1, owners={"sheet", "form"})
arrow("a2", [(B["r"], y1), (C["x"], y1)], "calls", 2, owners={"form", "service"})
arrow("a3", [(C["r"], y1), (G["x"], y1)], "one\ntransaction", 3, owners={"service", "db"})
cx = C["x"] + 20
yd = D["y"] + 50
arrow("a4", [(cx, C["b"]), (cx, yd), (D["r"], yd)], "after commit", 4, lab_at=0,
      owners={"service", "broadcast"})
arrow("a5", [(D["x"], yd), (F["r"], yd)], "push event\nover SSE", 5, dashed=True,
      owners={"broadcast", "open"})
yf = 755
arrow("a6", [(F["r"], yf), (E["x"], yf)], "refetch; computed Sheet comes back", 6, above=False,
      owners={"open", "load"})
ex = 1755
ye = 660
arrow("a7", [(E["r"], ye), (ex, ye), (ex, G["b"])], "", 7, lab_at=1, owners={"load", "db"})
s.text(ex + 24, ye - 60, "reads rows\nand content", 14, GREY)

# ---------- header ----------
HY, HH = -330, 290
X0, X1 = -40, 2000
s.rect(X0, HY, X1 - X0, HH, round_=False, fill="#f3f4f6", stroke="#9ca3af", sw=1)
s.text(X0 + 30, HY + 26, "A5E Party Sheets  ·  Character write path", 28, BLUE)
s.text(X0 + 30, HY + 78,
       "How one save reaches the database and every open Sheet.\n"
       "Companion to the Character write model diagram; answers its\n"
       "automation questions. No database triggers: each operation is\n"
       "one server function, like an Apex service class method.\n"
       "Decided 2026-11-28, ADR 0003.", 18, BLACK)
KX, KY = 1080, HY + 26
s.text(KX, KY, "Key", 22, BLACK)
s.line([(KX, KY + 60), (KX + 110, KY + 60)], arrow=True, stroke=BLUE, sw=2)
s.text(KX + 126, KY + 50, "Request or write", 16, BLACK)
s.line([(KX, KY + 104), (KX + 110, KY + 104)], arrow=True, stroke=BLUE, sw=2, style="dashed")
s.text(KX + 126, KY + 94, "Server push: server-sent events", 16, BLACK)
callout(KX + 14, KY + 150, 1)
s.text(KX + 40, KY + 140, "Order of one save, start to finish", 16, BLACK)
s.text(KX, KY + 180, "Shaded areas: where the code runs.\nLetters a to f: steps inside the service function.", 16, BLACK)

problems = check(s)
open(sys.argv[1] + ".md", "w").write(to_obsidian_md(s))
open(sys.argv[1] + ".svg", "w").write(to_svg(s))
print("\n".join(problems) or "no problems")
