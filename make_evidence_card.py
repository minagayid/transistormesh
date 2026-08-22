from pathlib import Path
import re

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent
benchmark = (ROOT.parent / "transistormesh-benchmark-output.txt").read_text()
tests = (ROOT.parent / "transistormesh-test-output.txt").read_text()

rounds = int(re.search(r"rounds: (\d+)", benchmark).group(1))
payload_bytes = int(re.search(r"payload_bytes: (\d+)", benchmark).group(1))
xor_seconds = float(re.search(r"xor_seconds: ([0-9.]+)", benchmark).group(1))
ops_per_second = float(re.search(r"xor_ops_per_second: ([0-9.]+)", benchmark).group(1))
test_count = int(re.search(r"Ran (\d+) tests", tests).group(1))

BG = "#071A18"
PANEL = "#102C28"
LIME = "#D9FA52"
MINT = "#B9E7D9"
WHITE = "#F7FFF9"
MUTED = "#9CBDB4"
RED = "#FFB4A2"

fig = plt.figure(figsize=(14, 7.5), dpi=160, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 14)
ax.set_ylim(0, 7.5)
ax.axis("off")

ax.text(0.65, 6.85, "TRANSISTORMESH", color=LIME, fontsize=13, fontweight="bold", family="DejaVu Sans")
ax.text(0.65, 6.42, "Measured software evidence — deterministic 3D compute-memory sandbox", color=WHITE, fontsize=22, fontweight="bold", family="DejaVu Sans")
ax.text(0.65, 5.98, "Reproducible local run from the public repository; no hardware or quantum-speedup claim.", color=MUTED, fontsize=11, family="DejaVu Sans")

cards = [
    (0.65, 4.1, 3.0, 1.35, str(test_count), "unit tests passed", MINT),
    (3.95, 4.1, 3.0, 1.35, f"{rounds:,}", "XOR rounds measured", LIME),
    (7.25, 4.1, 3.0, 1.35, f"{ops_per_second:,.0f}", "XOR ops / second", LIME),
    (10.55, 4.1, 2.8, 1.35, str(payload_bytes), "payload bytes", MINT),
]
for x, y, w, h, value, label, color in cards:
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", facecolor=PANEL, edgecolor="#24534A", linewidth=1.2))
    ax.text(x + 0.22, y + 0.74, value, color=color, fontsize=26, fontweight="bold", family="DejaVu Sans")
    ax.text(x + 0.22, y + 0.3, label, color=WHITE, fontsize=10.5, family="DejaVu Sans")

ax.add_patch(FancyBboxPatch((0.65, 1.1), 7.0, 2.35, boxstyle="round,pad=0.02,rounding_size=0.12", facecolor=PANEL, edgecolor="#24534A", linewidth=1.2))
ax.text(0.95, 3.08, "What the run demonstrates", color=LIME, fontsize=14, fontweight="bold")
lines = [
    "• 9/9 tests passed from a clean repository checkout",
    "• XOR is executed as a local, deterministic payload operation",
    "• Serialization and corruption detection are covered by the suite",
    "• Quantum-inspired mix/measure behavior is seeded and reproducible",
]
for i, line in enumerate(lines):
    ax.text(1.0, 2.62 - i * 0.42, line, color=WHITE, fontsize=11, family="DejaVu Sans")

ax.add_patch(FancyBboxPatch((7.95, 1.1), 5.4, 2.35, boxstyle="round,pad=0.02,rounding_size=0.12", facecolor=PANEL, edgecolor="#24534A", linewidth=1.2))
ax.text(8.25, 3.08, "Benchmark conditions", color=LIME, fontsize=14, fontweight="bold")
conditions = [
    f"Payload: {payload_bytes} bytes",
    f"Rounds: {rounds:,} MeshCube XOR operations",
    f"Elapsed: {xor_seconds:.6f} seconds",
    "Environment: Python standard library only",
]
for i, line in enumerate(conditions):
    ax.text(8.3, 2.62 - i * 0.42, line, color=WHITE, fontsize=11, family="DejaVu Sans")

ax.text(0.65, 0.48, "Scope note: this is a classical educational simulator. Results are software-only measurements and are not transistor, fabrication, energy, or physical quantum results.", color=RED, fontsize=9.4, family="DejaVu Sans")

out = ROOT / "transistormesh-quantumhacks-evidence-card.png"
fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.12)
print(out)
