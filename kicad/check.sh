#!/bin/bash
# Check the schematic (ERC), the PCB (DRC) and that both match, for every board. Needs Docker and jq.
# Usage: check.sh [kicad folder]
set -euo pipefail
cd "${1:-$(dirname "$0")}"

run() { # run <report> <kicad-cli arguments>
  docker run --rm -v "$PWD:/project:ro" -w /project kicad/kicad:9.0 sh -c '
    kicad-cli "$@" --severity-error --severity-warning --format json -o /tmp/report >&2 && cat /tmp/report
  ' sh "${@:2}" > "$1"
}

reports=$(mktemp -d)
failed=0
for board in esp-alarm-clock alarm-clock-buttons/alarm-clock-buttons; do
  run "$reports/erc.json" sch erc "$board.kicad_sch"
  run "$reports/drc.json" pcb drc --schematic-parity "$board.kicad_pcb"

  # KiCad reports a PCB that differs from its schematic as a warning: treat it as an error.
  problems=$(jq -r '
    def line($check): "\($check) [\(.type)] \(.description): \([.items[].description] | join(" / "))";
    (.sheets // [] | .[].violations[] | select(.severity == "error") | line("schematic")),
    (.violations // [] | .[] | select(.severity == "error") | line("PCB")),
    (.unconnected_items // [] | .[] | line("PCB")),
    (.schematic_parity // [] | .[] | line("schematic/PCB mismatch"))
  ' "$reports/erc.json" "$reports/drc.json")

  echo "== $board"
  if [ -n "$problems" ]; then
    echo "$problems"
    echo "$(wc -l <<< "$problems") problems found."
    failed=1
  else
    echo "No problem found."
  fi
done
exit $failed
