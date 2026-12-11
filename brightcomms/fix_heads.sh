#!/bin/sh
# Run in the site's web root. 1) one share image at the path 24 pages already use;
# 2) the two pages that use images/og-image.jpg point at it too;
# 3) the three *-hash.html service pages declare themselves canonical.
set -e
test -f images/og/brightcomms-og-1200x630.jpg || { echo "add a 1200x630 JPEG at images/og/brightcomms-og-1200x630.jpg first"; exit 1; }
sed -i.bak 's#/images/og-image\.jpg#/images/og/brightcomms-og-1200x630.jpg#g' index.html
for p in operator-network-measurements-benchmarking operator-ran-optimization operator-network-planning; do
  sed -i.bak "s#https://www.brightcomms.com/$p\.html#https://www.brightcomms.com/$p-hash.html#g" "$p-hash.html"
done
rm -f ./*.bak
