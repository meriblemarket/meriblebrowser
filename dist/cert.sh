osslsigncode sign \
  -pkcs12 ~/certs/mycert.pfx \
  -pass "hakyreftyp" \
  -n "Merible Browser" \
  -t http://digicert.com \
  -h sha256 \
  -in /mnt/c/Users/Blain6n/Desktop/merible/merible_browser/merible_browser/dist/MeribleBrowser.exe \
  -out /mnt/c/Users/Blain6n/Desktop/merible/merible_browser/merible_browser/dist/MeribleBrowser.exe.tmp && mv -f /mnt/c/Users/Blain6n/Desktop/merible/merible_browser/merible_browser/dist/MeribleBrowser.exe.tmp /mnt/c/Users/Blain6n/Desktop/merible/merible_browser/merible_browser/dist/MeribleBrowser.exe

