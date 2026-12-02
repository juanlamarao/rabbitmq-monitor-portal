#!/bin/sh
set -eu

variant=${FRONTEND_VARIANT-classic}
case "$variant" in
    classic|modern) ;;
    *)
        printf '%s\n' 'FRONTEND_VARIANT deve ser classic ou modern.' >&2
        exit 1
        ;;
esac

html_root=/usr/share/nginx/html
entry="index-$variant.html"
test -s "$html_root/$entry"
ln -sfn "$entry" "$html_root/index.html"
