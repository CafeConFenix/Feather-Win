import ctypes, json, os, queue, sys, threading, tkinter as tk
from tkinter import ttk, messagebox
from . import core, i18n, scan
from .i18n import t, pick

TXT, WARN, RED, GREEN = "#efedf8", "#fbbf24", "#f87171", "#34d399"
# name: (background, sidebar, card, accent, accent2, scrollbar thumb, muted text)
THEMES = {
 "Aurora": ("#14111f", "#0e0b17", "#1e1a33", "#7c5cff", "#ff5fa2", "#3a3458", "#9a96b3"),
 "Ocean": ("#0b1519", "#070f12", "#12252c", "#0ea5e9", "#14b8a6", "#244650", "#8fa9b3"),
 "Ember": ("#181211", "#100b0a", "#241b19", "#f97316", "#f43f5e", "#4a3832", "#b0a19b"),
}
def apply_theme(n):
    global BG, SIDE, CARD, ACC, ACC2, THUMB, MUT
    BG, SIDE, CARD, ACC, ACC2, THUMB, MUT = THEMES.get(n, THEMES["Aurora"])
apply_theme("Aurora")
CFG = os.path.join(os.path.dirname(core.BACKUP), "config.json")
def load_cfg():
    try:
        with open(CFG, encoding="utf-8") as f: return json.load(f)
    except Exception: return {}
def save_cfg(**k):
    d = load_cfg(); d.update(k)
    try:
        os.makedirs(os.path.dirname(CFG), exist_ok=True)
        with open(CFG, "w", encoding="utf-8") as f: json.dump(d, f)
    except Exception: pass

F, FB, FH, FBIG = ("Segoe UI", 10), ("Segoe UI Semibold", 10), ("Segoe UI Semibold", 16), ("Segoe UI Semibold", 22)
RISKC = {1: GREEN, 2: WARN, 3: RED}

def fmt(b):
    for u in ("B", "KB", "MB", "GB"):
        if b < 1024 or u == "GB": return "%.1f %s" % (b, u) if u != "B" else "%d B" % b
        b /= 1024

def main():
    if not core.is_admin():
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, "" if getattr(sys, "frozen", False) else "-m featherwin", None, 1); return
    App().mainloop()

class Switch(tk.Canvas):
    def __init__(s, m, on, cmd, bg=None):
        super().__init__(m, width=42, height=22, bg=bg or CARD, highlightthickness=0, cursor="hand2"); s.on, s.cmd = on, cmd
        s.draw(); s.bind("<Button-1>", lambda e: s.cmd(not s.on))
    def draw(s):
        s.delete("all"); c = ACC2 if s.on else "#3a4258"
        s.create_oval(1, 1, 21, 21, fill=c, outline=c); s.create_oval(21, 1, 41, 21, fill=c, outline=c); s.create_rectangle(11, 1, 31, 21, fill=c, outline=c)
        x = 23 if s.on else 3; s.create_oval(x, 3, x + 16, 19, fill="white", outline="white")
    def set(s, v): s.on = bool(v); s.draw()

def btn(p, text, cmd, color=None, **k):
    color = color or ACC
    o = dict(bg=color, fg="white", activebackground=color, activeforeground="white", relief="flat", bd=0, padx=16, pady=8, font=FB, cursor="hand2")
    o.update(k)
    return tk.Button(p, text=text, command=cmd, **o)

class Scroll(tk.Frame):
    def __init__(s, m):
        super().__init__(m, bg=BG); c = tk.Canvas(s, bg=BG, highlightthickness=0); sb = ttk.Scrollbar(s, command=c.yview, style="Mod.Vertical.TScrollbar")
        c.configure(yscrollcommand=sb.set); sb.pack(side="right", fill="y"); c.pack(side="left", fill="both", expand=True)
        s.inner = tk.Frame(c, bg=BG); w = c.create_window((0, 0), window=s.inner, anchor="nw")
        s.inner.bind("<Configure>", lambda e: c.configure(scrollregion=c.bbox("all"))); c.bind("<Configure>", lambda e: c.itemconfigure(w, width=e.width))
        c.bind("<Enter>", lambda e: c.bind_all("<MouseWheel>", lambda ev: c.yview_scroll(-1 * (ev.delta // 120), "units")))

class App(tk.Tk):
    def __init__(s):
        super().__init__(); i18n.detect(); s.cfg = load_cfg(); i18n.set_lang(s.cfg.get("lang", i18n.cur)); apply_theme(s.cfg.get("theme", "Aurora"))
        s.level, s.cl, s.deep = tk.IntVar(value=2), tk.BooleanVar(value=True), tk.BooleanVar(value=True)
        s.page, s.issues, s.scanned, s.job = "health", [], False, {"run": False, "txt": ""}
        sw, sh = s.winfo_screenwidth(), s.winfo_screenheight()
        w, h = min(1180, sw - 60), min(840, sh - 110)
        s.geometry("%dx%d+%d+%d" % (w, h, (sw - w) // 2, max(8, (sh - h) // 3))); s.minsize(1040, 700)
        ico = os.path.join(getattr(sys, "_MEIPASS", os.path.join(os.path.dirname(__file__), "..")), "assets", "icon.ico")
        if os.path.exists(ico):
            try: s.iconbitmap(ico)
            except tk.TclError: pass
        s.styl = ttk.Style(s); s.styl.theme_use("clam")
        s.report_callback_exception = lambda et, ev, tb: s.err(ev)
        s.build()

    def restyle(s):
        st = s.styl; s.configure(bg=BG)
        st.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TXT, rowheight=32, borderwidth=0, font=F)
        st.configure("Treeview.Heading", background=SIDE, foreground=MUT, borderwidth=0, relief="flat", font=FB, padding=(8, 8))
        st.map("Treeview", background=[("selected", ACC)]); st.map("Treeview.Heading", background=[("active", CARD)])
        st.configure("Horizontal.TProgressbar", troughcolor=CARD, background=ACC2, borderwidth=0, lightcolor=ACC2, darkcolor=ACC2)
        st.layout("Mod.Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
        st.configure("Mod.Vertical.TScrollbar", background=THUMB, troughcolor=BG, bordercolor=BG, lightcolor=THUMB, darkcolor=THUMB, relief="flat", borderwidth=0, arrowsize=10, width=10)
        st.map("Mod.Vertical.TScrollbar", background=[("active", ACC), ("pressed", ACC)], lightcolor=[("active", ACC), ("pressed", ACC)], darkcolor=[("active", ACC), ("pressed", ACC)])

    def err(s, e):
        try:
            os.makedirs(os.path.dirname(core.BACKUP), exist_ok=True)
            with open(os.path.join(os.path.dirname(core.BACKUP), "error.log"), "a", encoding="utf-8") as f: f.write(repr(e) + "\n")
        except Exception: pass
        messagebox.showerror("FeatherWin", str(e))

    def bg(s, fn, done=None):
        q = queue.Queue()
        def w():
            try: q.put((True, fn()))
            except Exception as e: q.put((False, e))
        threading.Thread(target=w, daemon=True).start()
        def poll():
            try: ok, r = q.get_nowait()
            except queue.Empty: s.after(80, poll); return
            if not ok: s.busy(False); s.job["run"] = False; s.err(r); r = None
            if done: done(r)
        poll()

    def busy(s, on):
        s.status.config(text=t("busy") if on else "")
        (s.bar.start(12) if on else s.bar.stop())

    # ---------- layout ----------
    def build(s):
        s.restyle(); s.title("FeatherWin")
        for w in s.winfo_children(): w.destroy()
        side = tk.Frame(s, bg=SIDE, width=210); side.pack(side="left", fill="y"); side.pack_propagate(False)
        tk.Label(side, text="🪶 FeatherWin", bg=SIDE, fg=TXT, font=FH).pack(anchor="w", padx=18, pady=(22, 0))
        tk.Label(side, text=t("sub"), bg=SIDE, fg=MUT, font=("Segoe UI", 8), wraplength=170, justify="left").pack(anchor="w", padx=18, pady=(0, 20))
        s.navb = {}
        for k in ("health", "dash", "opt", "clean", "start"):
            b = tk.Button(side, text="   " + t(k), anchor="w", relief="flat", bd=0, font=F, cursor="hand2", padx=12, pady=10, bg=SIDE, fg=MUT,
                          activebackground=CARD, activeforeground=TXT, command=lambda k=k: s.show(k)); b.pack(fill="x", padx=10, pady=2); s.navb[k] = b
        lf = tk.Frame(side, bg=SIDE); lf.pack(side="bottom", pady=16)
        for l in i18n.LANGS: btn(lf, l.upper(), lambda l=l: (i18n.set_lang(l), save_cfg(lang=l), s.build()), ACC if i18n.cur == l else CARD, padx=10, pady=4).pack(side="left", padx=3)
        tf = tk.Frame(side, bg=SIDE); tf.pack(side="bottom", pady=(0, 10))
        for n, v in THEMES.items():
            sq = tk.Frame(tf, bg=v[3], width=22, height=22, cursor="hand2", highlightthickness=2, highlightbackground=TXT if v[3] == ACC else SIDE)
            sq.pack(side="left", padx=4); sq.bind("<Button-1>", lambda e, n=n: (apply_theme(n), save_cfg(theme=n), s.build()))
        main = tk.Frame(s, bg=BG); main.pack(side="left", fill="both", expand=True)
        bot = tk.Frame(main, bg=BG); bot.pack(side="bottom", fill="x", padx=24, pady=(0, 10))
        s.status = tk.Label(bot, text="", bg=BG, fg=MUT, font=F); s.status.pack(side="left")
        s.bar = ttk.Progressbar(bot, mode="indeterminate", length=200); s.bar.pack(side="right")
        s.pages = {}
        for k, f in (("health", s.p_health), ("dash", s.p_dash), ("opt", s.p_opt), ("clean", s.p_clean), ("start", s.p_start)):
            fr = tk.Frame(main, bg=BG); s.pages[k] = fr; f(fr)
        s.show(s.page)

    def show(s, k):
        s.page = k
        for n, f in s.pages.items(): f.pack_forget()
        s.pages[k].pack(fill="both", expand=True, padx=24, pady=20)
        for n, b in s.navb.items(): b.config(bg=CARD if n == k else SIDE, fg=TXT if n == k else MUT)

    def head(s, p, text): tk.Label(p, text=text, bg=BG, fg=TXT, font=FH).pack(anchor="w", pady=(0, 12))

    # ---------- health check ----------
    def p_health(s, p):
        s.head(p, t("health")); hero = tk.Frame(p, bg=CARD); hero.pack(fill="x")
        txt = tk.Frame(hero, bg=CARD); txt.pack(side="left", padx=20, pady=16, fill="x", expand=True)
        tk.Label(txt, text=t("hsub"), bg=CARD, fg=TXT, font=F, wraplength=470, justify="left").pack(anchor="w")
        s.stepl = tk.Label(txt, text="", bg=CARD, fg=ACC2, font=FB, anchor="w", wraplength=470, justify="left"); s.stepl.pack(anchor="w", pady=(6, 0))
        tk.Checkbutton(txt, text=t("deep"), variable=s.deep, command=s.render_health, bg=CARD, fg=TXT, selectcolor=BG, activebackground=CARD, activeforeground=TXT, font=F, wraplength=470, justify="left").pack(anchor="w", pady=(8, 0))
        s.hbtn = tk.Frame(hero, bg=CARD); s.hbtn.pack(side="right", padx=20)
        s.hsum = tk.Label(p, text="", bg=BG, fg=TXT, font=FB); s.hsum.pack(anchor="w", pady=(10, 4))
        s.hscroll = Scroll(p); s.hscroll.pack(fill="both", expand=True); s.render_health()

    def render_health(s):
        for w in s.hbtn.winfo_children() + s.hscroll.inner.winfo_children(): w.destroy()
        fx = s.scanned and (any(i["fix"] for i in s.issues) or s.deep.get())
        big = dict(font=("Segoe UI Semibold", 13), padx=22, pady=14)
        if fx: btn(s.hbtn, t("fixall"), s.do_fix, ACC2, **big).pack()
        sec = fx
        btn(s.hbtn, t("again") if s.scanned else t("analyzepc"), s.do_scan, CARD if sec else ACC, **({} if sec else big)).pack(pady=(8, 0) if sec else 0)
        n = lambda v: sum(1 for i in s.issues if i["sev"] == v)
        s.hsum.config(text=(t("hsum").format(c=n(3), w=n(2), i=n(1)) if s.issues else t("allok")) if s.scanned else "", fg=TXT if s.issues else GREEN)
        inner = s.hscroll.inner
        if not s.scanned: tk.Label(inner, text=t("hintro"), bg=BG, fg=MUT, font=F, justify="left", wraplength=700).pack(anchor="w", pady=10)
        for title, items in ((t("sec_auto"), [i for i in s.issues if i["fix"]]), (t("sec_manual"), [i for i in s.issues if not i["fix"]])):
            if items: tk.Label(inner, text=title, bg=BG, fg=ACC, font=FB, justify="left", wraplength=700).pack(anchor="w", pady=(12, 4))
            for i in items: s.issue_row(inner, i)

    def issue_row(s, inner, i):
        r = tk.Frame(inner, bg=CARD); r.pack(fill="x", pady=3)
        tk.Frame(r, bg={3: RED, 2: WARN, 1: ACC}[i["sev"]], width=5).pack(side="left", fill="y")
        right = tk.Frame(r, bg=CARD); right.pack(side="right", padx=12, pady=8)
        tag, col = (t("restart"), ACC) if i["defer"] else ((t("auto"), GREEN) if i["fix"] else (t("manual"), WARN))
        tk.Label(right, text=tag, bg=CARD, fg=col, font=("Segoe UI Semibold", 9)).pack(anchor="e")
        for g in ([] if i["fix"] else i["go"]):
            btn(right, pick(g[0]), lambda tg=g[1]: s.goto(tg), ACC, padx=12, pady=5, font=("Segoe UI Semibold", 9)).pack(anchor="e", pady=(4, 0))
        body = tk.Frame(r, bg=CARD); body.pack(side="left", fill="x", expand=True, padx=12, pady=8)
        tk.Label(body, text=pick(i["title"]), bg=CARD, fg=TXT, font=FB, anchor="w", wraplength=480, justify="left").pack(anchor="w")
        if i["detail"]: tk.Label(body, text=i["detail"][:220], bg=CARD, fg=MUT, font=("Segoe UI", 9), wraplength=480, justify="left").pack(anchor="w")
        if i["adv"]: tk.Label(body, text="➜ " + pick(i["adv"]), bg=CARD, fg=WARN, font=("Segoe UI", 9), wraplength=480, justify="left").pack(anchor="w", pady=(2, 0))

    def goto(s, target):
        try: os.startfile(target)
        except Exception as e: s.err(e)

    def track(s):
        try: s.stepl.config(text=s.job["txt"] if s.job["run"] else "")
        except tk.TclError: return
        if s.job["run"]: s.after(300, s.track)

    def do_scan(s):
        s.job.update(run=True, txt=""); s.busy(True); s.track()
        def done(r):
            s.job["run"] = False; s.busy(False); s.issues, s.scanned = r or [], r is not None; s.render_health()
        s.bg(lambda: scan.scan(lambda n, tot, nm: s.job.update(txt="%d/%d · %s" % (n + 1, tot, pick(nm)))), done)

    def do_fix(s):
        if not messagebox.askyesno("FeatherWin", t("fixconfirm") + (t("deepnote") if s.deep.get() else "")): return
        deep = s.deep.get(); fx = [i for i in s.issues if i["fix"]]; s.job.update(run=True, txt=""); s.busy(True); s.track()
        def work():
            res = scan.fix_all(fx, lambda n, tot, i: s.job.update(txt="%s %d/%d · %s" % (t("fixing"), n + 1, tot, pick(i["title"]))), deep)
            s.job.update(txt=t("rescan") + "...")
            return res, scan.scan(lambda n, tot, nm: s.job.update(txt="%s %d/%d · %s" % (t("rescan"), n + 1, tot, pick(nm))), keep_tried=True)
        def done(r):
            s.job["run"] = False; s.busy(False)
            if not r: return
            res, left = r; s.issues, s.scanned = left, True; s.render_health()
            todo = [i for i in left if not i["fix"] and not i["defer"]]
            msg = t("fixdone").format(ok=sum(1 for _, g, _e in res if g), bad=sum(1 for _, g, _e in res if not g), m=len(todo))
            if todo: msg += "\n\n" + "\n".join("• " + pick(i["title"]) for i in todo[:6])
            if any(i["reboot"] for i, g, _e in res if g): msg += "\n\n" + t("softrestart")
            messagebox.showinfo("FeatherWin", msg)
        s.bg(work, done)

    # ---------- dashboard ----------
    def p_dash(s, p):
        s.head(p, t("dash")); rb = tk.Frame(p, bg=BG); rb.pack(side="bottom", fill="x", pady=(6, 0))
        top = tk.Frame(p, bg=CARD); top.pack(fill="x")
        left = tk.Frame(top, bg=CARD); left.pack(side="left", padx=20, pady=16)
        tk.Label(left, text=t("lvl"), bg=CARD, fg=MUT, font=F).pack(anchor="w")
        row = tk.Frame(left, bg=CARD); row.pack(anchor="w", pady=6)
        for v in (1, 2, 3):
            tk.Radiobutton(row, text=t("p%d" % v), variable=s.level, value=v, indicatoron=False, bg=CARD, fg=TXT, selectcolor=RISKC[v], activebackground=RISKC[v],
                           relief="flat", bd=0, padx=14, pady=6, font=FB, cursor="hand2").pack(side="left", padx=3)
        for v in (1, 2, 3):
            r = tk.Frame(left, bg=CARD); r.pack(anchor="w", pady=1)
            tk.Label(r, text="● " + t("p%d" % v), bg=CARD, fg=RISKC[v], font=("Segoe UI Semibold", 9), width=14, anchor="w").pack(side="left", anchor="n")
            tk.Label(r, text=t("d%d" % v), bg=CARD, fg=MUT, font=("Segoe UI", 9), wraplength=400, justify="left", anchor="w").pack(side="left")
        tk.Checkbutton(left, text=t("alsoclean"), variable=s.cl, bg=CARD, fg=TXT, selectcolor=BG, activebackground=CARD, activeforeground=TXT, font=F).pack(anchor="w")
        btn(top, t("go"), s.optimize_now, ACC2, font=("Segoe UI Semibold", 13), padx=22, pady=14).pack(side="right", padx=20)
        grid = tk.Frame(p, bg=BG); grid.pack(fill="x", pady=14); s.cards = {}
        for i, k in enumerate(("ram", "cpu", "disk", "st", "up", "score")):
            c = tk.Frame(grid, bg=CARD); c.grid(row=i // 3, column=i % 3, sticky="nsew", padx=5, pady=5); grid.columnconfigure(i % 3, weight=1)
            tk.Label(c, text=t(k), bg=CARD, fg=MUT, font=F).pack(anchor="w", padx=14, pady=(10, 0))
            s.cards[k] = tk.Label(c, text="…", bg=CARD, fg=TXT, font=FBIG); s.cards[k].pack(anchor="w", padx=14, pady=(0, 10))
        tk.Label(p, text=t("top"), bg=BG, fg=MUT, font=FB).pack(anchor="w")
        s.top = tk.Text(p, height=9, bg=CARD, fg=TXT, relief="flat", font=("Consolas", 10), padx=12, pady=8, state="disabled"); s.top.pack(fill="both", expand=True, pady=6)
        btn(rb, t("analyze"), s.analyze, CARD).pack(side="right"); btn(rb, t("freeram"), s.free_ram, ACC).pack(side="right", padx=6); s.analyze()

    def analyze(s):
        s.busy(True)
        def done(r):
            s.busy(False)
            if not r: return
            sc = core.score(); h, m = divmod(r["up"] // 60, 60)
            for k, v in (("ram", "%d%%" % r["ram"]), ("cpu", "%d%%" % r["cpu"]), ("disk", fmt(r["free"])), ("st", str(r["start"])), ("up", "%dh %dm" % (h, m)), ("score", "%d%%" % sc)):
                s.cards[k].config(text=v, fg=(ACC2 if k == "score" and sc > 60 else TXT))
            s.top.config(state="normal"); s.top.delete("1.0", "end")
            for n, kb in r["top"]: s.top.insert("end", "%-36s %9s\n" % (n, fmt(kb * 1024)))
            s.top.config(state="disabled")
        s.bg(core.snapshot, done)

    def free_ram(s):
        s.busy(True)
        def done(r):
            s.busy(False); s.analyze()
            if r is not None: messagebox.showinfo("FeatherWin", t("ramfreed").format(f=fmt(r)))
        s.bg(core.free_ram, done)

    def optimize_now(s):
        lv = s.level.get()
        if not messagebox.askyesno("FeatherWin", t("confirm").format(l=t("p%d" % lv))): return
        s.busy(True)
        def work():
            core.restore_point(); n = 0
            for tw in core.TW:
                if tw["risk"] <= lv and core.is_applied(tw) is False: core.apply_tweak(tw); n += 1
            freed = sum(core.clean(c) for c in core.SAFE_CLEAN) if s.cl.get() else 0
            try: ram = core.free_ram()
            except Exception: ram = 0
            return n, freed, ram
        def done(r):
            s.busy(False); s.analyze(); s.refresh_opt()
            if r: messagebox.showinfo("FeatherWin", t("doneopt").format(n=r[0], f=fmt(r[1])) + "\n" + t("ramfreed").format(f=fmt(r[2])))
        s.bg(work, done)

    # ---------- optimize ----------
    def p_opt(s, p):
        bar = tk.Frame(p, bg=BG); bar.pack(fill="x"); s.head(bar, t("opt"))
        btn(bar, t("undo"), s.undo_all, CARD).pack(side="right"); btn(bar, t("refresh"), lambda: s.refresh_opt(), CARD).pack(side="right", padx=6)
        sc = Scroll(p); sc.pack(fill="both", expand=True); s.sw = {}
        for cat in core.CATS:
            tk.Label(sc.inner, text=t("c_" + cat), bg=BG, fg=ACC, font=FB).pack(anchor="w", pady=(12, 4))
            for tw in [x for x in core.TW if x["cat"] == cat]:
                r = tk.Frame(sc.inner, bg=CARD); r.pack(fill="x", pady=2, ipady=4)
                sw = Switch(r, False, lambda v, tw=tw: s.flip(tw, v)); sw.pack(side="left", padx=12); s.sw[tw["id"]] = sw
                tk.Label(r, text=pick(tw["name"]), bg=CARD, fg=TXT, font=F, anchor="w").pack(side="left", fill="x", expand=True)
                tk.Label(r, text=t("p%d" % tw["risk"]), bg=CARD, fg=RISKC[tw["risk"]], font=("Segoe UI Semibold", 9)).pack(side="right", padx=14)
        s.refresh_opt()

    def refresh_opt(s):
        def done(r):
            for k, v in (r or {}).items():
                if k in s.sw: s.sw[k].set(v)
        s.bg(lambda: {tw["id"]: core.is_applied(tw) for tw in core.TW}, done)

    def flip(s, tw, v):
        s.busy(True)
        def done(r):
            s.busy(False); st = core.is_applied(tw); s.sw[tw["id"]].set(st); s.analyze()
            if r and bool(st) != v: messagebox.showwarning("FeatherWin", t("blocked"))
        s.bg(lambda: ((core.apply_tweak if v else core.undo_tweak)(tw), True)[1], done)

    def undo_all(s):
        if messagebox.askyesno("FeatherWin", t("undoq")):
            s.busy(True); s.bg(core.undo_all, lambda _: (s.busy(False), s.refresh_opt(), messagebox.showinfo("FeatherWin", t("undone"))))

    # ---------- cleaner ----------
    def p_clean(s, p):
        bar = tk.Frame(p, bg=BG); bar.pack(fill="x"); s.head(bar, t("clean"))
        btn(bar, t("cleansel"), s.do_clean, ACC2).pack(side="right"); btn(bar, t("scan"), s.scan_junk, CARD).pack(side="right", padx=6)
        s.ctot = tk.Label(p, text="", bg=BG, fg=ACC2, font=FB); s.ctot.pack(anchor="w")
        sc = Scroll(p); sc.pack(fill="both", expand=True); s.cv, s.cs = {}, {}
        for c in core.CLEAN_IDS:
            r = tk.Frame(sc.inner, bg=CARD); r.pack(fill="x", pady=2, ipady=4); on = c in core.SAFE_CLEAN
            sw = Switch(r, on, lambda v, c=c: s.cv[c].set(v)); sw.pack(side="left", padx=12); s.cv[c] = sw
            tk.Label(r, text=t("k_" + c), bg=CARD, fg=TXT, font=F).pack(side="left")
            s.cs[c] = tk.Label(r, text="—", bg=CARD, fg=MUT, font=F); s.cs[c].pack(side="right", padx=14)

    def scan_junk(s):
        s.busy(True)
        def done(r):
            s.busy(False)
            for c, v in (r or {}).items(): s.cs[c].config(text=fmt(v), fg=TXT if v else MUT)
            s.ctot.config(text="%s: %s" % (t("found"), fmt(sum((r or {}).values()))))
        s.bg(lambda: {c: core.clean_size(c) for c in core.CLEAN_IDS}, done)

    def do_clean(s):
        sel = [c for c in core.CLEAN_IDS if s.cv[c].on]; s.busy(True)
        def done(r):
            s.busy(False); s.ctot.config(text="%s: %s" % (t("freed"), fmt(r or 0))); s.scan_junk()
        s.bg(lambda: sum(core.clean(c) for c in sel), done)

    # ---------- startup ----------
    def p_start(s, p):
        s.sortcol, s.sortrev = "n", False
        bar = tk.Frame(p, bg=BG); bar.pack(fill="x"); s.head(bar, t("start"))
        btn(bar, t("toggle"), s.toggle, ACC).pack(side="right"); btn(bar, t("refresh"), s.load_start, CARD).pack(side="right", padx=6)
        wrap = tk.Frame(p, bg=BG); wrap.pack(fill="both", expand=True)
        sb = ttk.Scrollbar(wrap, orient="vertical", style="Mod.Vertical.TScrollbar"); sb.pack(side="right", fill="y")
        s.tree = ttk.Treeview(wrap, columns=("n", "c", "i", "s"), show="headings", selectmode="browse", yscrollcommand=sb.set)
        sb.config(command=s.tree.yview)
        for c, w in (("n", 170), ("c", 380), ("i", 80), ("s", 90)): s.tree.column(c, width=w)
        s.tree.pack(side="left", fill="both", expand=True)
        s.tree.tag_configure("off", foreground=MUT); s.tree.tag_configure("heavy", foreground=WARN)
        s.load_start()

    def sort_by(s, c):
        s.sortrev = (not s.sortrev) if s.sortcol == c else False; s.sortcol = c; s.load_start(False)

    def load_start(s, reload=True):
        if reload or not hasattr(s, "items"): s.items = core.startup_items()
        key = {"n": lambda i: i["name"].lower(), "c": lambda i: i["cmd"].lower(), "i": lambda i: i["heavy"], "s": lambda i: i["en"]}[s.sortcol]
        order = sorted(range(len(s.items)), key=lambda n: key(s.items[n]), reverse=s.sortrev)
        for c, k in (("n", "name"), ("c", "cmd"), ("i", "impact"), ("s", "state")):
            arrow = (" ▼" if s.sortrev else " ▲") if s.sortcol == c else ""
            s.tree.heading(c, text=t(k) + arrow, command=lambda c=c: s.sort_by(c))
        s.tree.delete(*s.tree.get_children())
        for n in order:
            i = s.items[n]
            s.tree.insert("", "end", iid=str(n), values=(i["name"], i["cmd"], t("heavy" if i["heavy"] else "normal"), t("on" if i["en"] else "off")),
                          tags=("off",) if not i["en"] else (("heavy",) if i["heavy"] else ()))

    def toggle(s):
        for iid in s.tree.selection():
            i = s.items[int(iid)]; core.set_startup(i, not i["en"])
        s.load_start(); s.analyze()
