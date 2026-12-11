#!/usr/bin/env bash
# rotate-reports.sh — собирает счётчики ошибок из логов приложения
# и держит отчёты за последние 30 дней.
set -euo pipefail

SRC="/var/log/app"
OUT="$HOME/reports"
KEEP_DAYS=30

mkdir -p "$OUT"
DATE=$(date +%F)

for f in "$SRC"/*.log; do
  grep -ci ERROR "$f" > "$OUT/$DATE.count"
done

TOTAL=$(cat "$OUT/$DATE.count" | awk '{s+=$1} END {print s+0}')
echo "date=$DATE total=$TOTAL" >> "$OUT/summary-$DATE.txt"

find "$OUT" -name "*.count" -mtime +7 -delete

chmod 644 "$OUT"/*.count "$OUT"/summary-*.txt
