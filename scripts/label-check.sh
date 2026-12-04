#!/usr/bin/env bash
#
# Model-label integrity check
#
# The corpus-check script found one task UUID whose generated program was
# byte-identical under two different model directories. If that is the norm,
# then "Raw Data/<Model>/" does not identify the generating model, and the
# corpus cannot support a per-model study no matter how well it compiles.
#
# This samples many UUIDs that appear under more than one model and asks:
# how many DISTINCT file contents are there across those models?
#
#   distinct == number of models   -> labels are meaningful, probe was a fluke
#   distinct == 1                  -> labels are not distinguishing models
#
# Usage:  bash label-check.sh [workdir] [uuids-to-sample]

set -u
WORK="${1:-$HOME/Desktop/CAPSTONE PROJECT/corpus-check}"
SAMPLE_N="${2:-60}"
CLONE="$WORK/repo"
GEN="$WORK/generated-java.txt"

[ -s "$GEN" ] || { echo "FAIL: $GEN missing. Run corpus-check.sh first."; exit 1; }

MAP="$WORK/uuid-model-map.txt"
echo "building uuid -> model map from $(wc -l < "$GEN" | tr -d ' ') generated programs..."

# The directory depth under "Raw Data/<Model>/" is NOT uniform in this repo.
# Counting fields from the end therefore lands on a metric folder for some
# paths and on the model for others, which silently merges the two. So:
#   model -> first component after the fixed, known prefix "<clone>/Raw Data/"
#   uuid  -> last-but-one component, counted from the end
# Each end is anchored to something that does not move. Whatever sits in
# between can vary in depth without corrupting either key.
PREFIX="$CLONE/Raw Data/"
awk -v pre="$PREFIX" '
  {
    if (index($0, pre) != 1) { bad++; next }
    rest = substr($0, length(pre)+1)
    n = split(rest, a, "/")
    if (n < 2) { bad++; next }
    print a[n-1] "\t" a[1] "\t" $0
  }
  END { if (bad) printf("  WARNING: %d paths not under expected prefix, skipped\n", bad) }
' "$GEN" > "$MAP"

# The authoritative model list is the top-level directories themselves.
# Anything in the model column that is not one of these means extraction drifted.
ls "$CLONE/Raw Data" 2>/dev/null | sort > "$WORK/model-dirs.txt"
echo "  model directories on disk: $(tr '\n' ' ' < "$WORK/model-dirs.txt")"

echo "  sample of extracted keys:"
head -2 "$MAP" | awk -F'\t' '{printf "    uuid=%s  model=%s\n", $1, $2}'

# uuid column must be a uuid. Check COLUMN 1 only: column 3 is the full path
# and always contains ".java", so grepping the whole line always fails.
if ! head -1 "$MAP" | cut -f1 \
     | grep -qE '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'; then
  echo "  FAIL: uuid column is not a uuid. Path shape is not what we expect."
  exit 1
fi

# model column must be a subset of the real directories. This is the check
# that would have caught metric names leaking into the model column.
cut -f2 "$MAP" | sort -u > "$WORK/model-col.txt"
STRAY=$(comm -23 "$WORK/model-col.txt" "$WORK/model-dirs.txt" | tr '\n' ' ')
if [ -n "${STRAY// /}" ]; then
  echo "  FAIL: model column contains values that are not model directories:"
  echo "        $STRAY"
  echo "        Extraction is landing on the wrong path component."
  exit 1
fi
echo "  distinct uuids: $(cut -f1 "$MAP" | sort -u | wc -l | tr -d ' ')"
echo "  distinct models: $(tr '\n' ' ' < "$WORK/model-col.txt")"

echo "  depth under Raw Data/<Model>/ (levels, incl. filename):"
awk -v pre="$PREFIX" '
  index($0, pre)==1 { rest=substr($0, length(pre)+1); print split(rest, a, "/") }
' "$GEN" | sort -n | uniq -c | awk '{printf "    %s levels: %s files\n", $2, $1}'

echo
echo "=============================================="
echo " how many MODELS does each uuid appear under?"
echo "=============================================="
cut -f1,2 "$MAP" | sort -u | cut -f1 | uniq -c | awk '{print $1}' \
  | sort -n | uniq -c \
  | awk '{printf "  uuid appears under %s model(s):  %s uuids\n", $2, $1}'

echo
echo "=============================================="
echo " content comparison across models"
echo "=============================================="

# uuids present under 2+ distinct models
MULTI="$WORK/multi-model-uuids.txt"
cut -f1,2 "$MAP" | sort -u | cut -f1 | uniq -c \
  | awk '$1 > 1 {print $2}' > "$MULTI"
NMULTI=$(wc -l < "$MULTI" | tr -d ' ')
echo "uuids appearing under 2+ models: $NMULTI"

if [ "$NMULTI" -eq 0 ]; then
  echo
  echo "VERDICT: every uuid lives under exactly one model."
  echo "         Labels are structurally sound. The earlier probe must have"
  echo "         matched on something other than a shared task id."
  exit 0
fi

PICK="$WORK/multi-sample.txt"
sort -R "$MULTI" 2>/dev/null | head -n "$SAMPLE_N" > "$PICK" || head -n "$SAMPLE_N" "$MULTI" > "$PICK"
echo "sampling $(wc -l < "$PICK" | tr -d ' ') of them..."
echo

SAME=0; DIFF=0; PARTIAL=0
DETAIL="$WORK/label-detail.txt"
: > "$DETAIL"

SKIPPED=0
while IFS= read -r uuid; do
  # one representative file per model for this uuid
  reps=$(awk -F'\t' -v u="$uuid" '$1==u {if (!seen[$2]++) print $3}' "$MAP")
  names=$(awk -F'\t' -v u="$uuid" '$1==u {if (!seen[$2]++) print $2}' "$MAP" | tr '\n' ',')
  hashes=$(printf '%s\n' "$reps" | tr '\n' '\0' | xargs -0 md5 -q 2>/dev/null)
  nmodels=$(printf '%s\n' "$hashes" | grep -c . || true)
  nuniq=$(printf '%s\n' "$hashes" | sort -u | grep -c . || true)
  printf '%s\tmodels=%s\tdistinct=%s\t%s\n' "$uuid" "$nmodels" "$nuniq" "$names" >> "$DETAIL"
  # fewer than 2 models means there is nothing to compare. Counting these as
  # "identical" is vacuously true and would bias the result toward RED.
  if [ "$nmodels" -lt 2 ]; then SKIPPED=$((SKIPPED+1)); continue; fi
  if   [ "$nuniq" -eq 1 ];        then SAME=$((SAME+1))
  elif [ "$nuniq" -eq "$nmodels" ]; then DIFF=$((DIFF+1))
  else PARTIAL=$((PARTIAL+1)); fi
done < "$PICK"

TOT=$((SAME+DIFF+PARTIAL))
echo "  skipped (1 model only, nothing to compare) : $SKIPPED"
echo "  identical across all its models : $SAME"
echo "  distinct per model              : $DIFF"
echo "  partially shared                : $PARTIAL"
echo "  (detail: $DETAIL)"
echo

echo "=============================================="
echo " VERDICT"
echo "=============================================="
if [ "$TOT" -eq 0 ]; then
  echo "INCONCLUSIVE  every sampled uuid had only one model. Nothing was compared."
  echo "              The multi-model list and the map disagree, which is a bug."
  exit 1
fi
PCT_SAME=$(( SAME * 100 / TOT ))
if [ "$PCT_SAME" -ge 50 ]; then
  echo "RED    ${PCT_SAME}% of shared uuids are byte-identical across models."
  echo "       The model directory is not telling you who generated the file."
  echo "       Do NOT use this corpus for per-model claims. It is still fine"
  echo "       for pure tool-vs-tool disagreement, which does not need labels."
elif [ "$PCT_SAME" -ge 10 ]; then
  echo "AMBER  ${PCT_SAME}% identical. Mostly labelled correctly, but a real"
  echo "       overlap exists. Likely trivial tasks where every model emits the"
  echo "       same code. Deduplicate by content hash WITHIN each task before"
  echo "       any per-model comparison, and report how many you dropped."
else
  echo "GREEN  only ${PCT_SAME}% identical, consistent with trivial tasks"
  echo "       coinciding. Labels are sound. Still dedupe by content hash as"
  echo "       a hygiene step, but this does not threaten the design."
fi
echo
echo "Reminder: the 10 metric folders are copies of the same file. Collapse"
echo "them first or you will inflate every count by roughly 10x."
