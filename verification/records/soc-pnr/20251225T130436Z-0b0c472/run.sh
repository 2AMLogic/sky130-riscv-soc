#!/usr/bin/env bash
# Issue #37, operator ruling 2026-12-24: one run at placement_density 0.35, two threads.
RUN=/home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z
cd "$RUN/repo" || exit 1
export PDK=sky130A PATH="$RUN/bin:$PATH"
date -u +%FT%TZ > "$RUN/start_utc"
"$RUN/venv/bin/klt" place-and-route flow/soc/pnr_request.json --threads 2 --format json > build/pnr_result.json 2> "$RUN/klt.stderr.log"
echo $? > "$RUN/exit_code"
date -u +%FT%TZ > "$RUN/end_utc"
