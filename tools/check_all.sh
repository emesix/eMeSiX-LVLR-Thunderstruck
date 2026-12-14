#!/usr/bin/env bash
# Full electrical build check (HDA-002 CI, O-49): pytest, ruff, generator determinism, KiCad ERC, DRC + schematic parity.
# Usage: tools/check_all.sh [output-dir]   (default: docs/sync/results). Re-runnable; writes only to output-dir and a tmp copy.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/docs/sync/results}"
mkdir -p "$OUT"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cd "$ROOT"
status=0

tree="$(git diff --quiet -- . ":(exclude)docs/sync/results" && echo clean || echo DIRTY)"  # before tee truncates summary.txt
echo "== commit: $(git rev-parse --short HEAD) $tree" | tee "$OUT/summary.txt"

if uv run pytest -q -rsx --junitxml="$OUT/pytest-junit.xml" >"$OUT/pytest.txt" 2>&1; then
  echo "[OK]   pytest: $(tail -1 "$OUT/pytest.txt")" | tee -a "$OUT/summary.txt"
else
  echo "[FAIL] pytest: $(tail -1 "$OUT/pytest.txt")" | tee -a "$OUT/summary.txt"; status=1
fi
sed -i 's/ hostname="[^"]*"//' "$OUT/pytest-junit.xml"  # no machine name in published results

if uv run ruff check . >"$OUT/ruff.txt" 2>&1 && uv run ruff format --check . >>"$OUT/ruff.txt" 2>&1; then
  echo "[OK]   ruff check + format" | tee -a "$OUT/summary.txt"
else
  echo "[FAIL] ruff (see ruff.txt)" | tee -a "$OUT/summary.txt"; status=1
fi

# generator determinism: regenerate the schematic in a copy, the committed files must not change
git archive HEAD | tar -x -C "$TMP"
if (cd "$TMP" && git init -q && git add -A && git -c user.name=x -c user.email=x@x commit -qm base \
    && python3 hardware/lc200/kicad/tools/generate.py >/dev/null 2>&1 \
    && python3 hardware/lc200/kicad/tools/generate.py --rc2 >/dev/null 2>&1 \
    && git diff --quiet && test -z "$(git status --porcelain)"); then
  echo "[OK]   generator reproduces the committed KiCad files" | tee -a "$OUT/summary.txt"
else
  echo "[FAIL] generator output differs from the committed files" | tee -a "$OUT/summary.txt"; status=1
fi

if command -v kicad-cli >/dev/null; then
  kicad-cli sch erc --severity-all -o "$OUT/erc.rpt" hardware/lc200/kicad/lc200.kicad_sch >/dev/null 2>&1 || true
  erc="$(grep -E 'ERC messages' "$OUT/erc.rpt" || echo 'no summary')"
  if grep -qE 'ERC messages: 0 ' "$OUT/erc.rpt"; then
    echo "[OK]   KiCad ERC ($(kicad-cli version)): $erc" | tee -a "$OUT/summary.txt"
  else
    echo "[FAIL] KiCad ERC: $erc" | tee -a "$OUT/summary.txt"; status=1
  fi
  for sch in power/lc200_power controller/lc200_ctrl; do  # RC2 (HW-010)
    rpt="$OUT/erc_rc2_$(basename "$sch").rpt"
    kicad-cli sch erc --severity-all -o "$rpt" "hardware/lc200/kicad-rc2/$sch.kicad_sch" >/dev/null 2>&1 || true
    sed -i 's|^\*\* Created on .*|** Created on (stripped) **|' "$rpt"
    if grep -qE 'ERC messages: 0 ' "$rpt"; then
      echo "[OK]   KiCad ERC RC2 $(basename "$sch"): $(grep -E 'ERC messages' "$rpt")" | tee -a "$OUT/summary.txt"
    else
      echo "[FAIL] KiCad ERC RC2 $(basename "$sch"): $(grep -E 'ERC messages' "$rpt" || echo 'no summary')" | tee -a "$OUT/summary.txt"; status=1
    fi
  done
  kicad-cli pcb drc --schematic-parity --severity-all -o "$OUT/drc.rpt" hardware/lc200/kicad/lc200.kicad_pcb >/dev/null 2>&1 || true
  drc="$(grep -E '^\*\* Found' "$OUT/drc.rpt" | sed 's/\*\* Found //; s/ \*\*//' | paste -sd ',' -)"
  if grep -q 'Found 0 DRC violations' "$OUT/drc.rpt" && grep -q 'Found 0 unconnected pads' "$OUT/drc.rpt" \
      && grep -q 'Found 0 Footprint errors' "$OUT/drc.rpt"; then
    echo "[OK]   KiCad DRC + schematic parity: $drc" | tee -a "$OUT/summary.txt"
  else
    echo "[FAIL] KiCad DRC + schematic parity: $drc" | tee -a "$OUT/summary.txt"; status=1
  fi
  for pcb in hardware/lc200/kicad-rc2/*/*.kicad_pcb; do  # RC2 boards that have a layout (HW-010 §9 step 3)
    [ -e "$pcb" ] || continue
    rpt="$OUT/drc_rc2_$(basename "$pcb" .kicad_pcb).rpt"
    kicad-cli pcb drc --schematic-parity --severity-all -o "$rpt" "$pcb" >/dev/null 2>&1 || true
    sed -i 's|^\*\* Created on .*|** Created on (stripped) **|' "$rpt"
    drc="$(grep -E '^\*\* Found' "$rpt" | sed 's/\*\* Found //; s/ \*\*//' | paste -sd ',' -)"
    if grep -q 'Found 0 DRC violations' "$rpt" && grep -q 'Found 0 unconnected pads' "$rpt" \
        && grep -q 'Found 0 Footprint errors' "$rpt"; then
      echo "[OK]   KiCad DRC RC2 $(basename "$pcb"): $drc" | tee -a "$OUT/summary.txt"
    elif [ -e "$(dirname "$pcb")/PLACEMENT_ONLY" ] && grep -q 'Found 0 DRC violations' "$rpt" \
        && grep -q 'Found 0 Footprint errors' "$rpt"; then  # placed, not routed yet: only missing connections
      echo "[WARN] KiCad DRC RC2 $(basename "$pcb") (placement only, not routed): $drc" | tee -a "$OUT/summary.txt"
    else
      echo "[FAIL] KiCad DRC RC2 $(basename "$pcb"): $drc" | tee -a "$OUT/summary.txt"; status=1
    fi
  done
  sed -i 's|^\*\* Created on .*|** Created on (stripped) **|' "$OUT/drc.rpt" "$OUT/erc.rpt"
else
  echo "[WARN] kicad-cli not found: ERC, DRC and netlist comparison skipped (not a full electrical build)" | tee -a "$OUT/summary.txt"
  status=1
fi

exit $status
