#!/bin/sh
# Follow the homepage "Sign up free" link and the pricing "Start now" link; print each hop.
UA='Mozilla/5.0 (passive check)'
date -u +%FT%TZ
echo "homepage link: $(curl -s -A "$UA" https://www.demandsphere.com/ | grep -o 'href="/signup/"[^>]*>[^<]*' | head -1)"
echo "--- Sign up free"; curl -sIL -A "$UA" https://www.demandsphere.com/signup/ | grep -iE '^(HTTP|location)'
echo "--- Start now (pricing)"; curl -s -o /dev/null -w '%{http_code} %{url_effective}\n' -L -A "$UA" 'https://auth.demandsphere.com/auth/realms/DemandSphere/protocol/openid-connect/registrations?client_id=ginza_app&redirect_uri=https%3A%2F%2Fv4-app.demandsphere.com%2Fsignin&response_type=code&ui_locales=en'
echo "--- sitemap lists /signup/: $(curl -s -A "$UA" https://www.demandsphere.com/sitemap.xml | grep -c '<loc>https://www.demandsphere.com/signup/</loc>')"
