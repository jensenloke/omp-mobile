set -eo pipefail
shasum -a256 -c pairguard/frozen.sha256 >/dev/null
.venv/bin/python pairguard/blind.py
shasum -a256 pairguard/{blind.py,triples.txt,revivals.txt,ordinary.txt,guards.txt,matched.txt,tasks.txt,test.json,inputs.json} >pairguard/blind.sha256
