source "$(dirname "$0")/env.sh"
export RUNTIME_NODE_MODULES="$RT/node/node_modules"
mkdir -p build/ppt/ready
test -e build/ppt/node_modules || ln -s "$RT/node/node_modules" build/ppt/node_modules
cp src/deck.mjs build/ppt/
"$RT/node/bin/node" --check build/ppt/deck.mjs
"$RT/node/bin/node" build/ppt/deck.mjs >logs/deck.log 2>&1
cp build/ppt/ready/Thesis_09_Supervisor_Presentation.pptx .
