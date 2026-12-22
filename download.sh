B=https://raw.githubusercontent.com
for e in ar-tafsir-muyassar ar-tafseer-al-saddi ar-tafsir-ibn-kathir; do mkdir -p $e; for i in $(seq 1 114); do echo "$B/spa5k/tafsir_api/main/tafsir/$e/$i.json $e/$i.json"; done; done | timeout 250 xargs -P 24 -n 2 sh -c 'curl -sf -m 40 "$0" -o "$1"'
for q in ara-quranuthmanihaf ara-quransimple; do timeout 30 curl -sf $B/fawazahmed0/quran-api/1/editions/$q.json -o $q.json; done
