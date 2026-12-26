# Copy only the files pinned in the omp-mobile research checkout.
set -eu
root=$(cd "$(dirname "$0")/../../.." && pwd)
manifest="$root/src/readings.sha256"
cd "${OMP_ROUTER_DIR:?set the source lab path}"
shasum -a256 -c "$manifest"
target=$(mktemp -d "${TMPDIR:-/tmp}/omp-readings.XXXXXXXX")
while read -r digest file;do
 mkdir -p "$target/$(dirname "$file")"
 cp "$file" "$target/$file"
done < "$manifest"
(cd "$target";shasum -a256 -c "$manifest")
echo "$target"
