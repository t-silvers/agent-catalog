set -eu
test "$(cat .build/message)" = ready
printf 'test\n'
