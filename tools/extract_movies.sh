#!/bin/bash
# Extract all movie assets from the game pak into export/FemmeSoule/movies/
set -u
ROOT="C:/Users/ASUS/Desktop/FemmeSoule"
PAK="/d/cs/steamapps/common/PUKEY_GODDESS_SHOT_TRICK/PUKEY_GODDESS_SHOT_TRICK/Content/Paks/PUKEY_GODDESS_SHOT_TRICK-Windows.pak"
OUT="$ROOT/export/FemmeSoule/movies"
REPAK="$ROOT/tools/repak/repak.exe"
LIST="$ROOT/export/FemmeSoule/movies/_list.txt"

mkdir -p "$OUT"
"$REPAK" list "$PAK" | grep -i '\.mp4$' | sort > "$LIST"
echo "entries: $(wc -l < "$LIST")"

total=$(wc -l < "$LIST"); i=0; fail=0
while IFS= read -r ent; do
  i=$((i+1))
  rel="${ent#PUKEY_GODDESS_SHOT_TRICK/}"
  dest="$OUT/$rel"
  mkdir -p "$(dirname "$dest")"
  if "$REPAK" get "$PAK" "$ent" > "$dest" 2>"$OUT/_err.txt"; then
    sz=$(stat -c%s "$dest" 2>/dev/null || echo 0)
    if [ "$sz" -lt 1000 ]; then
      echo "SUSPECT small: $rel ($sz)"; fail=$((fail+1))
    fi
  else
    echo "FAIL: $rel"; cat "$OUT/_err.txt"; fail=$((fail+1))
  fi
  if [ $((i % 10)) -eq 0 ]; then echo "progress $i/$total (fail=$fail)"; fi
done < "$LIST"
echo "DONE $i files, fail=$fail"
du -sh "$OUT"
