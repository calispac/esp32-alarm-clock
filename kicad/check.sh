#!/bin/bash
# Check the schematic (ERC), the PCB (DRC) and that both match. Needs Docker and jq.
# Usage: check.sh [project folder]
set -euo pipefail
cd "${1:-$(dirname "$0")}"

run() { # run <report> <kicad-cli arguments>
  docker run --rm -v "$PWD:/project:ro" -w /project kicad/kicad:9.0 sh -c '
    kicad-cli "$@" --severity-error --severity-warning --format json -o /tmp/report >&2 && cat /tmp/report
  ' sh "${@:2}" > "$1"
}

reports=$(mktemp -d)
run "$reports/erc.json" sch erc esp-alarm-clock.kicad_sch
run "$reports/drc.json" pcb drc --schematic-parity esp-alarm-clock.kicad_pcb

# KiCad reports a PCB that differs from its schematic as a warning: treat it as an error.
problems=$(jq -r '
  def line($check): "\($check) [\(.type)] \(.description): \([.items[].description] | join(" / "))";
  (.sheets // [] | .[].violations[] | select(.severity == "error") | line("schematic")),
  (.violations // [] | .[] | select(.severity == "error") | line("PCB")),
  (.unconnected_items // [] | .[] | line("PCB")),
  (.schematic_parity // [] | .[] | line("schematic/PCB mismatch"))
' "$reports/erc.json" "$reports/drc.json")

if [ -n "$problems" ]; then
  echo "$problems"
  echo "$(wc -l <<< "$problems") problems found."
  exit 1
fi
echo "No problem found."
