"""Pull the routing engine out of index.html into worker_src.js (needed by test_route.js and classics.js)."""
import re, sys
h = open(sys.argv[1] if len(sys.argv) > 1 else 'index.html', encoding='utf8').read()
open('worker_src.js', 'w', encoding='utf8').write(re.search(r'id="worker-src">\n(.*?)</script>', h, re.S).group(1))
print('wrote worker_src.js')
