# Verilog Bench

**Describe a digital circuit in plain English. Get verified Verilog, a testbench, waveforms and schematics.**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-app-red) ![Icarus Verilog](https://img.shields.io/badge/Icarus%20Verilog-simulator-green) ![Yosys](https://img.shields.io/badge/Yosys-synthesis-orange)

**Live demo:** https://chinmayee-verilog-bench.streamlit.app
(An access code is required. Please contact the author.)

Built by **Chinmayee K**, ECE (3rd Semester), NIE Mysuru, as the AI-integrated experiential learning project for Digital Electronics. Topic: RTL and HDL generation with AI.

---

## What it does

You type a circuit description such as *"4-bit ALU with add, subtract, AND, OR"*. An LLM (Gemini) writes the Verilog design and a self-checking testbench. Icarus Verilog simulates them automatically. If the code fails to compile or a test fails, the simulator's error is sent back to the AI, which fixes its own code. This repeats up to 5 times.

When the tests pass, the app shows the results, an explanation, waveforms, schematics and the code.

> The AI proposes, the simulator verifies, and the error feedback makes the AI improve.

## Features

- **Quick start buttons** for 32 circuits in four groups: logic gates, combinational, sequential and FSM.
- **Auto-fix loop:** compile errors and failed tests go back to the AI, up to 5 attempts.
- **Live progress:** shows each step while it works.
- **Results dashboard:** attempts needed, tests passed, logic cell count.
- **Interactive waveform:** choose signals and a time window.
- **Schematics:** RTL view and gate-level view drawn with Yosys and Graphviz, with zoom and SVG download.
- **Cell breakdown** after synthesis.
- **Optimize with AI:** the AI rewrites the design with fewer gates, the same testbench re-verifies it, and Yosys compares the cell counts before and after.
- **Download** everything as a zip (design, testbench, waveform, explanation).

## How it works

```
Plain-English description
        |
        v
Gemini writes design.v + testbench tb.v + explanation
        |
        v
Icarus Verilog compiles and simulates (iverilog, vvp)
        |
   pass?  --- no --->  error message + old code sent back to Gemini (max 5 tries)
        |
       yes
        v
Waveform (VCD), schematic (Yosys + Graphviz), cell count, explanation
```

## Tech stack

| Tool | Role |
|---|---|
| Python | Application logic |
| Streamlit | Web interface |
| Gemini API | Generates and fixes Verilog and testbenches |
| Icarus Verilog | Compiles and simulates the design |
| Yosys + Graphviz | Synthesis, schematics and cell counts |
| vcdvcd + matplotlib | Reads and plots waveforms |

## Project structure

```
verilog-bench/
├── app.py                  # the whole application
├── requirements.txt        # Python libraries
├── packages.txt            # system packages (iverilog, yosys, graphviz)
├── .streamlit/
│   └── config.toml         # theme
└── README.md
```

## Run it locally

1. Install **Python 3.10+**, **Icarus Verilog**, **Yosys** and **Graphviz**, and make sure `iverilog`, `yosys` and `dot` work in your terminal.
2. Install the Python libraries:
   ```
   pip install streamlit google-genai vcdvcd matplotlib
   ```
3. Create `.streamlit/secrets.toml` with your own values:
   ```
   GEMINI_API_KEY = "your_gemini_api_key"
   APP_PASSWORD = "choose_an_access_code"
   ```
   Get a free key from [Google AI Studio](https://aistudio.google.com). Never commit this file.
4. Run:
   ```
   python -m streamlit run app.py
   ```

## Deploy on Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, `packages.txt` and `.streamlit/config.toml` to GitHub. **Do not** push `secrets.toml`.
2. On [share.streamlit.io](https://share.streamlit.io), create an app from this repository with `app.py` as the main file.
3. Paste `GEMINI_API_KEY` and `APP_PASSWORD` under **Advanced settings, Secrets**.

## Limitations

- The AI writes the testbench too, so a weak testbench can let wrong code pass. Read the generated code and check a few values by hand.
- Tested on small and medium circuits. Large designs would need longer prompts and may fail more often.
- Cell counts come from Yosys generic synthesis. They are good for comparing two versions of a design, but they are not the area of a real chip.
- The free Gemini tier can be busy. The app retries automatically.

## Author

**Chinmayee K**
ECE, 3rd Semester, NIE Mysuru
Digital Electronics: AI-integrated experiential learning project
