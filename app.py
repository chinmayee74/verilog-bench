import re, math, subprocess, time, os, tempfile, base64, io, zipfile
import streamlit as st
import pandas as pd
from google import genai
import vcdvcd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MODEL = "gemini-3.5-flash-lite"
INK, MUTED, ACCENT = "#16202E", "#5B6B7F", "#0D9488"

st.set_page_config(page_title="Verilog Bench | Chinmayee K", page_icon="⚡", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root {--bg:#F6F8FB; --card:#FFFFFF; --ink:#16202E; --muted:#5B6B7F; --line:#E3E8F0; --accent:#0D9488;}
html, body, .stApp, .stMarkdown, p, label, button, input, textarea {font-family: 'Inter', sans-serif;}
.stApp {background: var(--bg);}
#MainMenu, footer, header {visibility: hidden;}
.block-container {padding-top: 1.4rem; max-width: 1100px;}

.hero {background: linear-gradient(120deg, #0F172A 0%, #1E3A5F 62%, #0F766E 135%); border-radius: 18px;
       padding: 28px 34px; margin-bottom: 0.9rem; box-shadow: 0 8px 24px rgba(15,23,42,0.18);}
.hero, .hero * {color: #FFFFFF !important;}
.hero .t {font-size: 2.15rem; font-weight: 700; letter-spacing: -0.6px; line-height: 1.15;}
.hero .s {margin-top: 6px; opacity: 0.85; font-size: 1.02rem;}
.hero .by {margin-top: 14px; padding-top: 10px; border-top: 1px solid rgba(255,255,255,0.22); font-size: 0.88rem;}
.pill {display: inline-block; background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.22);
       border-radius: 999px; padding: 3px 12px; font-size: 0.78rem; margin: 12px 6px 0 0;}

.steps {display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; margin-bottom: 0.4rem;}
.step {background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 10px 14px;}
.step b {color: var(--accent) !important; font-size: 0.72rem; letter-spacing: 0.1em;}
.step div {color: var(--ink) !important; font-size: 0.88rem; font-weight: 500; margin-top: 2px;}

.sec {font-size: 0.76rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase;
      color: var(--muted); margin: 1.3rem 0 0.45rem 0;}

div[data-testid="stMetric"] {background: var(--card); border: 1px solid var(--line); border-radius: 14px;
      padding: 14px 18px; box-shadow: 0 1px 2px rgba(15,23,42,0.05);}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {color: var(--muted) !important; font-weight: 500;}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {color: var(--ink) !important; font-weight: 700;}

.stButton > button, .stDownloadButton > button {border-radius: 10px; font-weight: 600;
      border: 1px solid var(--line); background: #FFFFFF;}
.stButton > button p, .stDownloadButton > button p {color: var(--ink);}
.stButton > button:hover, .stDownloadButton > button:hover {border-color: var(--accent);}
.stButton > button:hover p, .stDownloadButton > button:hover p {color: var(--accent);}
[data-testid^="stBaseButton-primary"], button[kind="primary"] {background: var(--accent) !important;
      border-color: var(--accent) !important;}
[data-testid^="stBaseButton-primary"] p, button[kind="primary"] p {color: #FFFFFF !important;}

div[role="radiogroup"] {gap: 8px; flex-wrap: wrap;}
div[role="radiogroup"] > label {background: #FFFFFF; border: 1px solid var(--line); border-radius: 999px;
      padding: 5px 16px; margin: 0 !important; cursor: pointer;}
div[role="radiogroup"] > label > div:first-child {display: none;}
div[role="radiogroup"] > label p {color: var(--ink); font-weight: 500; font-size: 0.9rem;}
div[role="radiogroup"] > label:has(input:checked) {background: var(--accent); border-color: var(--accent);}
div[role="radiogroup"] > label:has(input:checked) p {color: #FFFFFF !important;}
</style>
<div class="hero">
  <div class="t">Verilog Bench</div>
  <div class="s">Describe a digital circuit in plain English. Get verified Verilog, a testbench, waveforms and schematics.</div>
  <span class="pill">Gemini AI</span><span class="pill">Icarus Verilog</span><span class="pill">Yosys</span>
  <div class="by">Built by <b>Chinmayee K</b> &nbsp;|&nbsp; ECE, 3rd Semester, NIE Mysuru &nbsp;|&nbsp;
  Digital Electronics: AI-integrated experiential learning project</div>
</div>
<div class="steps">
  <div class="step"><b>STEP 1</b><div>Describe a circuit</div></div>
  <div class="step"><b>STEP 2</b><div>Gemini writes Verilog and tests</div></div>
  <div class="step"><b>STEP 3</b><div>Icarus verifies, errors go back to the AI</div></div>
  <div class="step"><b>STEP 4</b><div>Waveform, schematic and cell count</div></div>
</div>
""", unsafe_allow_html=True)

# ---------------- access code ----------------
if "auth" not in st.session_state:
    st.session_state.auth = False

if not st.session_state.auth:
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        with st.form("login"):
            st.markdown("**Enter the access code to continue**")
            code = st.text_input("Access code", type="password",
                                 label_visibility="collapsed", placeholder="Access code")
            go = st.form_submit_button("Unlock", type="primary", use_container_width=True)
        if go:
            if code == st.secrets["APP_PASSWORD"]:
                st.session_state.auth = True
                st.rerun()
            else:
                st.error("Wrong access code.")
    st.stop()

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

RULES = """DESIGN RULES:
- Beginner friendly: simple Verilog-2001 only, clear signal names, and a short comment on every block in plain English.
- Optimized: minimum logic and registers, no unused signals, no accidental latches, synthesizable.
- Header comment at the top: module name, inputs, outputs, what it does.

TESTBENCH RULES:
- Module named tb. Include: initial begin $dumpfile("wave.vcd"); $dumpvars(0, tb); end
- Test ALL input combinations only if the total number of input bits is 6 or fewer. Otherwise test 15 to 20 chosen cases (all zeros, all ones, carry, overflow, a few random values), and test every operation or select value at least twice.
- Never print more than 25 lines of test output.
- For clocked circuits, change inputs at negedge clk.
- If there are several implementations, check they all match.
- Print one line per test with inputs, actual output, expected output and PASS or FAIL.
- Print FAIL for any wrong result.
- At the end print: Summary: X tests run, Y passed
- Print ALL TESTS PASSED only if every test is correct, then call $finish.
Use plain Verilog-2001 that works in Icarus Verilog."""

EXPLAIN = """After the two code blocks, write a plain-text explanation starting with EXPLANATION: in at most 6 short lines, simple English for a 3rd semester ECE student: what the circuit does, how the code works, what the testbench covers, and one limitation."""

BIN = " Print all values in binary"


def gate(name):
    return f"2-input {name} gate. Test all input combinations." + BIN


PRESETS = {
    "Logic gates": {
        "AND": gate("AND"), "OR": gate("OR"), "NOT": "NOT gate (inverter). Test both inputs." + BIN,
        "NAND": gate("NAND"), "NOR": gate("NOR"), "XOR": gate("XOR"), "XNOR": gate("XNOR"),
        "All 7 gates": "A module with inputs a and b and outputs for AND, OR, NOT of a, NAND, NOR, XOR and XNOR. Test all input combinations." + BIN,
    },
    "Combinational": {
        "Half adder": "Half adder with sum and carry outputs. Test all input combinations." + BIN,
        "Full adder": "4-bit full adder using gate-level, dataflow and behavioral modelling." + BIN,
        "4-bit adder": "4-bit ripple carry adder with carry in and carry out." + BIN,
        "4-bit ALU": "4-bit ALU with add, subtract, AND, OR selected by a 2-bit op input." + BIN,
        "4:1 Mux": "4-to-1 multiplexer with a 2-bit select input." + BIN,
        "3-to-8 decoder": "3-to-8 decoder with an enable input." + BIN,
        "4-bit comparator": "4-bit magnitude comparator with greater, equal and less outputs." + BIN,
        "Priority encoder": "4-to-2 priority encoder with a valid output." + BIN,
    },
    "Sequential": {
        "D flip-flop": "D flip-flop with asynchronous active-high reset." + BIN,
        "T flip-flop": "T flip-flop with asynchronous reset." + BIN,
        "JK flip-flop": "JK flip-flop with asynchronous reset, including the toggle case." + BIN,
        "SR latch": "SR latch using gate-level, dataflow and behavioral modelling, including the invalid S=1 R=1 case.",
        "Up/down counter": "4-bit up/down counter with clock, synchronous reset and a direction input." + BIN,
        "Shift register": "4-bit shift register with serial in, serial out, parallel out and reset." + BIN,
        "Ring counter": "4-bit ring counter with clock and reset." + BIN,
        "Register": "4-bit register with clock, reset and load enable." + BIN,
    },
    "FSM": {
        "101 detector": "FSM that detects the sequence 101 on a serial input with overlapping allowed, with clock and reset.",
        "1011 detector": "FSM that detects the sequence 1011 on a serial input with overlapping allowed, with clock and reset.",
        "Traffic light": "Traffic light FSM with states red, green, yellow, cycling in that order, with clock and reset.",
        "Vending machine": "Vending machine FSM that accepts 5 and 10 rupee coins, dispenses at 15 rupees, with clock and reset.",
        "Parity checker": "Serial even parity checker FSM with clock and reset.",
        "Gray counter": "2-bit Gray code counter FSM with clock and reset.",
        "Door controller": "Automatic door FSM with states closed, opening, open, closing driven by a sensor input, with clock and reset.",
        "Sequence lock": "Digital lock FSM that unlocks when the serial input sequence 1 1 0 is entered, with clock and reset.",
    },
}

# signals that belong to the testbench itself, not to the circuit
HELPER = ("i_", "j_", "tests_", "test_", "total_", "pass", "fail", "err", "exp", "golden",
          "ref_", "idx", "loop", "num_", "check", "mismatch")


# ---------------- helpers ----------------
def ask(prompt):
    for _ in range(5):
        try:
            return client.models.generate_content(model=MODEL, contents=prompt).text
        except Exception:
            time.sleep(8)
    return None


def get_code(text):
    blocks = re.findall(r"```(?:verilog|systemverilog|v)?\n(.*?)```", text, re.S)
    return blocks[0], blocks[1]


def get_explanation(text):
    return text.rsplit("```", 1)[-1].strip()


def run_sim(design, tb):
    d = tempfile.mkdtemp()
    open(os.path.join(d, "design.v"), "w").write(design)
    open(os.path.join(d, "tb.v"), "w").write(tb)
    c = subprocess.run(["iverilog", "-o", "sim", "tb.v", "design.v"],
                       capture_output=True, text=True, cwd=d)
    if c.returncode != 0:
        return False, c.stderr, None
    r = subprocess.run(["vvp", "sim"], capture_output=True, text=True, cwd=d, timeout=30)
    out = r.stdout + r.stderr
    vcd = os.path.join(d, "wave.vcd")
    ok = "ALL TESTS PASSED" in out and "FAIL" not in out
    return ok, out, (open(vcd).read() if os.path.exists(vcd) else None)


def first_error(log):
    for line in log.splitlines():
        if "error" in line.lower() or "FAIL" in line:
            return line.strip()[:110]
    return "tests did not pass"


def count_tests(log):
    m = re.search(r"Summary:\s*(\d+)\s+tests?\s+run,\s*(\d+)\s+passed", log)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def short_log(log, n=12):
    lines = log.strip().splitlines()
    if len(lines) <= n + 4:
        return log
    return "\n".join(lines[:n] + [f"... {len(lines) - n - 3} more lines hidden ..."] + lines[-3:])


def modules_of(design):
    return re.findall(r"^\s*module\s+(\w+)", design, re.M)[:4]


def parse_stat(txt):
    counts = {}
    for line in (txt or "").splitlines():
        t = line.split()
        if len(t) < 2:
            continue
        if t[0].isdigit() and t[-1].startswith("$"):
            counts[t[-1]] = counts.get(t[-1], 0) + int(t[0])
        elif t[-1].isdigit() and t[0].startswith("$"):
            counts[t[0]] = counts.get(t[0], 0) + int(t[-1])
    return counts


def yosys(script, cwd):
    try:
        r = subprocess.run(["yosys", "-p", script], capture_output=True,
                           text=True, cwd=cwd, timeout=60)
        return r.stdout
    except Exception:
        return ""


def read_file(d, name):
    p = os.path.join(d, name)
    return open(p).read() if os.path.exists(p) else None


def stat_counts(out, d, m):
    c = parse_stat(read_file(d, f"stat_{m}.txt"))
    if not c:
        i = out.rfind("Printing statistics")
        c = parse_stat(out[i:] if i >= 0 else "")
    return c


def synth_stats(design):
    """Cell counts per module after generic synthesis (no drawing)."""
    d = tempfile.mkdtemp()
    open(os.path.join(d, "design.v"), "w").write(design)
    out = {}
    for m in modules_of(design):
        o = yosys(f"read_verilog design.v; synth -top {m}; tee -o stat_{m}.txt stat", d)
        out[m] = stat_counts(o, d, m)
    return out


def make_schematics(design):
    """Draws each module with Yosys + Graphviz. RTL view is clean, gate view is detailed."""
    d = tempfile.mkdtemp()
    open(os.path.join(d, "design.v"), "w").write(design)
    res = []
    for m in modules_of(design):
        yosys(f"read_verilog design.v; hierarchy -top {m}; proc; opt_clean; "
              f"show -format svg -width -prefix rtl_{m} -notitle {m}", d)
        if read_file(d, f"rtl_{m}.svg") is None:
            yosys(f"read_verilog design.v; proc; opt_clean; show -format svg -prefix rtl_{m} -notitle {m}", d)
        o = yosys(f"read_verilog design.v; synth -top {m}; "
                  f"show -format svg -prefix gate_{m} -notitle {m}; tee -o stat_{m}.txt stat", d)
        res.append({"name": m, "rtl": read_file(d, f"rtl_{m}.svg"),
                    "gate": read_file(d, f"gate_{m}.svg"),
                    "counts": stat_counts(o, d, m)})
    return res


def show_svg(svg, zoom):
    b64 = base64.b64encode(svg.encode()).decode()
    st.markdown(
        '<div style="overflow:auto; max-height:640px; border:1px solid #E3E8F0; '
        'border-radius:12px; background:#FFFFFF; padding:10px;">'
        f'<img src="data:image/svg+xml;base64,{b64}" style="width:{zoom}%;"></div>',
        unsafe_allow_html=True)


def wave_load(vcd_text):
    p = os.path.join(tempfile.mkdtemp(), "wave.vcd")
    open(p, "w").write(vcd_text)
    return vcdvcd.VCDVCD(p, store_tvs=True)


def visible_signals(v):
    """Top-level circuit signals only (testbench helper signals are hidden)."""
    names = [n for n in v.signals
             if n.count(".") == 1 and not n.split(".")[-1].lower().startswith(HELPER)]
    return names or list(v.signals)


def to_num(x):
    try:
        return float(int(x, 2))
    except ValueError:
        return float("nan")


def draw_wave(v, names, window):
    end = max(int(v.endtime), 1)
    fig, axes = plt.subplots(len(names), 1, figsize=(10, len(names) * 0.95 + 1), sharex=True)
    if len(names) == 1:
        axes = [axes]
    for ax, n in zip(axes, names):
        tv = v[n].tv
        times = [int(t) for t, _ in tv] + [end]
        vals = [to_num(x) for _, x in tv]
        if not tv or all(math.isnan(x) for x in vals):
            ax.text(0.5, 0.5, "undefined (x)", transform=ax.transAxes, ha="center", va="center",
                    fontsize=8, color="#5B6B7F")
        else:
            ax.step(times, vals + [vals[-1]], where="post", color="#0F766E", linewidth=1.6)
            ax.margins(y=0.5)
            if int(v[n].size) > 1:
                for i, (t, x) in enumerate(tv):
                    a, b = times[i], times[i + 1]
                    if b < window[0] or a > window[1] or math.isnan(vals[i]):
                        continue
                    mid = (max(a, window[0]) + min(b, window[1])) / 2
                    ax.text(mid, vals[i], x, fontsize=8, ha="center", va="bottom", color="#16202E")
        ax.set_yticks([])
        ax.grid(axis="x", color="#E3E8F0", linewidth=0.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.set_ylabel(n.split(".")[-1], rotation=0, ha="right", va="center")
    axes[-1].set_xlim(window[0], window[1])
    axes[-1].set_xlabel("time")
    fig.tight_layout()
    return fig


def make_zip(res):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("design.v", res["design"])
        z.writestr("tb.v", res["tb"])
        z.writestr("explanation.txt", res["explanation"])
        if res.get("vcd"):
            z.writestr("wave.vcd", res["vcd"])
    return buf.getvalue()


def total_counts(stats):
    agg = {}
    for c in stats.values():
        for k, v in c.items():
            agg[k] = agg.get(k, 0) + v
    return agg


def cells_total(counts):
    return sum(counts.values())


def generate(spec, max_tries, status):
    prompt = f"""Write Verilog for this circuit: {spec}
If the description is not a digital circuit, reply with only the word INVALID.
Otherwise reply with exactly this, in order:
1) a code block with the design module
2) a code block with a self-checking testbench
3) the explanation
{RULES}
{EXPLAIN}"""
    history, last_log = [], None
    for attempt in range(1, max_tries + 1):
        status.write(f"**Attempt {attempt}:** asking Gemini to write the design and testbench...")
        reply = ask(prompt)
        if reply is None:
            return {"error": "Gemini is busy. Please try again in a minute.", "history": history}
        if reply.strip().startswith("INVALID"):
            return {"error": "Please describe a digital circuit, like a counter, ALU or FSM.", "history": history}
        try:
            design, tb = get_code(reply)
        except Exception:
            history.append({"Attempt": attempt, "Result": "Bad format", "Detail": "Reply had no two code blocks"})
            status.write("The reply format was wrong, trying again...")
            continue
        status.write("Simulating with Icarus Verilog...")
        ok, log, vcd = run_sim(design, tb)
        last_log = log
        if ok:
            history.append({"Attempt": attempt, "Result": "Passed", "Detail": "All tests passed"})
            status.write("Passed. Drawing schematics with Yosys...")
            schem = make_schematics(design)
            tests_run, tests_ok = count_tests(log)
            return {"spec": spec, "attempts": attempt, "design": design, "tb": tb, "log": log,
                    "vcd": vcd, "explanation": get_explanation(reply), "history": history,
                    "schem": schem, "counts": total_counts({s["name"]: s["counts"] for s in schem}),
                    "tests": (tests_run, tests_ok), "opt": None}
        why = first_error(log)
        history.append({"Attempt": attempt, "Result": "Failed", "Detail": why})
        status.write(f"Failed: `{why}`. Sending the error back to the AI to fix...")
        prompt = f"""Spec: {spec}
Your previous design:
`````verilog
{design}
`````
Testbench:
`````verilog
{tb}
`````
Icarus output:
{log}
Fix the problem. Reply with exactly: corrected design code block, corrected testbench code block, then the explanation.
{RULES}
{EXPLAIN}"""
    return {"error": f"Did not pass in {max_tries} attempts.", "history": history, "log": last_log}


def optimize(res):
    prompt = f"""Here is a Verilog design that passes its testbench.
Rewrite it to use fewer logic gates and flip-flops while keeping the exact same module names, ports and behavior.
Keep it beginner friendly with short comments. Reply with exactly one ```verilog code block and nothing else.
`````verilog
{res['design']}
````"""
    reply = ask(prompt)
    if reply is None:
        return {"error": "Gemini is busy. Please try again in a minute."}
    blocks = re.findall(r"```(?:verilog|systemverilog|v)?\n(.*?)```", reply, re.S)
    if not blocks:
        return {"error": "The AI reply had no code block. Try again."}
    new = blocks[0]
    ok, log, _ = run_sim(new, res["tb"])
    if not ok:
        return {"ok": False, "design": new, "note": "The optimized version failed the testbench, so it was rejected."}
    return {"ok": True, "design": new, "counts": total_counts(synth_stats(new))}


# ---------------- results view ----------------
SECTIONS = ["Overview", "Simulation", "Waveform", "Schematic", "Code", "Optimize"]


def render_results(res):
    if "error" in res:
        st.error(res["error"])
        if res.get("history"):
            st.dataframe(pd.DataFrame(res["history"]), hide_index=True, use_container_width=True)
        if res.get("log"):
            with st.expander("Last simulator output"):
                st.code(res["log"])
        return

    run, ok = res["tests"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Attempts needed", res["attempts"])
    c2.metric("Tests passed", f"{ok} / {run}" if run is not None else "n/a")
    c3.metric("Logic cells", cells_total(res["counts"]) if res["counts"] else "n/a")
    c4.metric("Modules", len(res["schem"]))

    st.write("")
    # a radio (not st.tabs) so the chosen section stays open when you click things inside it
    section = st.radio("Section", SECTIONS, horizontal=True, key="section", label_visibility="collapsed")
    st.write("")

    if section == "Overview":
        st.success(f"Verified: the design passed its testbench in {res['attempts']} attempt(s).")
        st.markdown("**What this circuit does**")
        st.write(res["explanation"])
        st.markdown("**How the AI got there**")
        st.dataframe(pd.DataFrame(res["history"]), hide_index=True, use_container_width=True)
        st.download_button("Download everything (.zip)", make_zip(res),
                           file_name="verilog_bench_project.zip", mime="application/zip")

    elif section == "Simulation":
        st.code(short_log(res["log"]))
        with st.expander("Full simulator output"):
            st.code(res["log"])

    elif section == "Waveform":
        if not res.get("vcd"):
            st.info("This testbench did not produce a waveform file.")
        else:
            try:
                v = wave_load(res["vcd"])
                options = visible_signals(v)
                chosen = st.multiselect("Signals to show", options, default=options[:8],
                                        format_func=lambda n: n.split(".", 1)[-1])
                end = max(int(v.endtime), 1)
                window = st.slider("Time window", 0, end, (0, end)) if end > 1 else (0, end)
                if chosen:
                    st.pyplot(draw_wave(v, chosen, window))
                else:
                    st.info("Pick at least one signal.")
            except Exception as e:
                st.warning(f"Could not draw the waveform: {e}")
            st.download_button("Download wave.vcd", res["vcd"], file_name="wave.vcd", key="dl_vcd")

    elif section == "Schematic":
        mods = {s["name"]: s for s in res["schem"]}
        if not mods or not any(s["rtl"] or s["gate"] for s in mods.values()):
            st.info("Schematic tools (Yosys and Graphviz) are not available on this machine.")
        else:
            a, b, c = st.columns([1.1, 1.7, 1.4])
            name = a.selectbox("Module", list(mods)) if len(mods) > 1 else list(mods)[0]
            view = b.radio("View", ["RTL (clean)", "Gate-level (detailed)"], horizontal=True)
            zoom = c.slider("Zoom", 50, 300, 100, step=10)
            m = mods[name]
            kind = "rtl" if view.startswith("RTL") else "gate"
            svg = m[kind]
            if svg:
                show_svg(svg, zoom)
                st.download_button("Download this schematic (.svg)", svg,
                                   file_name=f"{name}_{kind}.svg", mime="image/svg+xml", key="dl_svg")
            else:
                st.info("Could not draw this view.")
            st.caption("RTL view shows the circuit as you describe it (adders, muxes, flip-flops). "
                       "Gate-level shows it after synthesis into basic gates, so it is busier.")
            if m["counts"]:
                st.markdown("**Cell breakdown after synthesis**")
                df = pd.DataFrame({"Cell": [k.strip("$_") for k in m["counts"]],
                                   "Count": list(m["counts"].values())}).set_index("Cell")
                st.bar_chart(df)

    elif section == "Code":
        st.markdown("**design.v**")
        st.code(res["design"], language="verilog")
        st.markdown("**tb.v (testbench)**")
        st.code(res["tb"], language="verilog")

    else:
        st.write("Ask the AI to rewrite the design with fewer gates. The new version must still pass "
                 "the same testbench, and Yosys counts the logic cells before and after.")
        if st.button("Optimize with AI", type="primary", key="opt_btn"):
            with st.spinner("Asking Gemini for a smaller design and re-verifying it..."):
                res["opt"] = optimize(res)
        opt = res.get("opt")
        if opt:
            if "error" in opt:
                st.error(opt["error"])
            elif not opt["ok"]:
                st.warning(opt["note"])
                with st.expander("Rejected design"):
                    st.code(opt["design"], language="verilog")
            else:
                before, after = cells_total(res["counts"]), cells_total(opt["counts"])
                x, y, z = st.columns(3)
                x.metric("Cells before", before)
                y.metric("Cells after", after, delta=after - before, delta_color="inverse")
                z.metric("Still passes tests", "Yes")
                keys = sorted(set(res["counts"]) | set(opt["counts"]))
                df = pd.DataFrame({"Cell": [k.strip("$_") for k in keys],
                                   "Before": [res["counts"].get(k, 0) for k in keys],
                                   "After": [opt["counts"].get(k, 0) for k in keys]}).set_index("Cell")
                st.bar_chart(df)
                if after >= before:
                    st.info("No improvement this time. The first design was already compact. "
                            "Try again for a different rewrite.")
                with st.expander("Optimized design", expanded=True):
                    st.code(opt["design"], language="verilog")
                st.caption("Cell counts come from Yosys generic synthesis. They are a good comparison "
                           "between two versions, but not the area of a real chip.")


# ---------------- main page ----------------
if "spec_text" not in st.session_state:
    st.session_state.spec_text = ""


def set_spec(text):
    st.session_state.spec_text = text


st.markdown('<div class="sec">Quick start</div>', unsafe_allow_html=True)
category = st.radio("Category", list(PRESETS), horizontal=True, key="cat", label_visibility="collapsed")
items = list(PRESETS[category].items())
cols = st.columns(4)
for i, (label, text) in enumerate(items):
    cols[i % 4].button(label, key=f"preset_{category}_{i}", on_click=set_spec, args=(text,),
                       use_container_width=True)

st.markdown('<div class="sec">Describe your circuit</div>', unsafe_allow_html=True)
st.text_area("Circuit description", key="spec_text", height=100, label_visibility="collapsed",
             placeholder="Pick a circuit above, or describe your own. Example: 4-bit counter with clock, reset and enable.")

with st.expander("Settings"):
    st.slider("Maximum attempts for the AI to fix its own errors", 1, 5, 5, key="max_tries")

b1, b2, _ = st.columns([1.4, 0.8, 4])
go = b1.button("Generate and verify", type="primary", use_container_width=True)
b2.button("Clear", on_click=set_spec, args=("",), use_container_width=True)

if go:
    spec = st.session_state.spec_text.strip()
    if not spec:
        st.warning("Pick a circuit above or describe your own.")
    else:
        st.session_state.section = "Overview"
        with st.status("Generating and verifying...", expanded=True) as status:
            result = generate(spec, st.session_state.max_tries, status)
            failed = "error" in result
            status.update(label="Finished with a problem" if failed else "Verified",
                          state="error" if failed else "complete", expanded=False)
        st.session_state.result = result

if st.session_state.get("result"):
    st.markdown('<div class="sec">Results</div>', unsafe_allow_html=True)
    render_results(st.session_state.result)

st.markdown("---")
st.caption("Chinmayee K, ECE, NIE Mysuru. Code is written by an LLM and checked with Icarus Verilog and Yosys.")

