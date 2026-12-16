#!/bin/bash
set +e
echo '==== cz.js ===='
cat /tmp/cz.js
echo
echo '==== payload attempts ===='
for u in   'https://www.panewslab.com/zh/newsflash/_payload.json'   'https://www.panewslab.com/zh/newsflash?_payload=1'   'https://www.panewslab.com/api/articles?type=FLASH&page=1&pageSize=20'   'https://www.panewslab.com/api/flash'   'https://www.panewslab.com/_ipx/' 
 do
  code=$(curl -sL -A 'Mozilla/5.0' --max-time 12 -o /tmp/pna.out -w '%{http_code}' -H 'Accept: application/json' "$u")
  echo "$code $u"
  head -c 180 /tmp/pna.out | tr '\n' ' '
  echo
 done
# Find fetch URLs in newsflash chunk and its imports
rg -o 'https?://[^"`]+|/api/[^"`]+|graphql[^"`]{0,40}|useFetch\([^)]{0,80}|\$fetch\([^)]{0,80}' /tmp/cz.js | head -40
# Download imported chunk Cz references
imps=$(rg -o '\./[A-Za-z0-9_-]+\.js' /tmp/cz.js | sort -u)
echo "imports: $imps"
for i in $imps; do
  base=$(basename "$i")
  curl -sL -A 'Mozilla/5.0' --max-time 15 "https://www.panewslab.com/_/assets/v2/static/$base" -o "/tmp/pn-$base"
  echo "=== $base $(wc -c < /tmp/pn-$base) ==="
  rg -o '.{0,40}(newsflash|FLASH|flash|/api/|graphql|articles)[^"]{0,60}' "/tmp/pn-$base" | head -20
done
