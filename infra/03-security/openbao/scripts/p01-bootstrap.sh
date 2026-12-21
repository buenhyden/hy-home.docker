#!/usr/bin/env bash
# RUN-0105 W1 source bootstrap: copy the reviewed helpers of one approved commit into a
# fresh owner-only tmpfs directory and check each against the pinned hash below.
# Run it only through p01_run (RUN-0085), which reads this file from that same commit:
#   p01_run <commit> infra/03-security/openbao/scripts/p01-bootstrap.sh <commit>
# Path variables go to $XDG_RUNTIME_DIR/p01-window.vars; load them with
# `. "$XDG_RUNTIME_DIR/p01-window.vars"`. A stale pin stops here, before any secret is read.
[ "$#" -eq 1 ] || { echo "usage: p01-bootstrap.sh <approved 40-character commit>" >&2; exit 2; }
P01_APPROVED_COMMIT=$1
unset LD_PRELOAD LD_LIBRARY_PATH PYTHONHOME PYTHONPATH
P01_HOME_ROOT=/home/hyunyoun/data/hy-home.docker
test "$P01_HOME_ROOT" = "$(/usr/bin/realpath -e -- "$P01_HOME_ROOT")" || exit 1
test "$(/usr/bin/stat -c '%d:%i:%u' -- "$P01_HOME_ROOT")" = 64512:4338469:1000 || exit 1
test ! -L "$P01_HOME_ROOT/.git" || exit 1
test "$(/usr/bin/stat -c '%d:%i:%u' -- "$P01_HOME_ROOT/.git")" = 64512:4338470:1000 || exit 1
case "${P01_APPROVED_COMMIT:?}" in *[!0-9a-f]*) exit 1 ;; esac
test "${#P01_APPROVED_COMMIT}" = 40 || exit 1
P01_COMMIT="$(/usr/bin/env -i PATH=/usr/bin:/bin GIT_CONFIG_NOSYSTEM=1 \
  GIT_CONFIG_GLOBAL=/dev/null GIT_NO_REPLACE_OBJECTS=1 /usr/bin/git \
  --git-dir="$P01_HOME_ROOT/.git" rev-parse --verify "$P01_APPROVED_COMMIT^{commit}")" || exit 1
test "$P01_COMMIT" = "$P01_APPROVED_COMMIT" || exit 1
P01_RUNTIME_DIR="${XDG_RUNTIME_DIR:?}"
test -d "$P01_RUNTIME_DIR" || exit 1
test ! -L "$P01_RUNTIME_DIR" || exit 1
test "$P01_RUNTIME_DIR" = "$(/usr/bin/realpath -e -- "$P01_RUNTIME_DIR")" || exit 1
test "$(/usr/bin/stat -c '%u:%a' -- "$P01_RUNTIME_DIR")" = "$(/usr/bin/id -u):700" || exit 1
test "$(/usr/bin/findmnt -n -T "$P01_RUNTIME_DIR" -o FSTYPE)" = tmpfs || exit 1
P01_CLIENT_DIR="$(/usr/bin/mktemp -d "$P01_RUNTIME_DIR/p01-client.XXXXXX")" || exit 1
# A copy that failed a pin never survives, and the window records no path to it.
ok=0
trap '[ "${ok:-}" = 1 ] || /usr/bin/rm -rf -- "$P01_CLIENT_DIR"' EXIT
P01_SCRIPT_DIR="$P01_CLIENT_DIR/infra/03-security/openbao/scripts"
/usr/bin/install -d -m 0700 "$P01_SCRIPT_DIR" "$P01_CLIENT_DIR/infra/03-security/openbao/config/policies" || exit 1
set -C  # never overwrite a copied source file
while read -r P01_SOURCE_HASH P01_SOURCE_PATH; do
  /usr/bin/env -i PATH=/usr/bin:/bin GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
    GIT_NO_REPLACE_OBJECTS=1 /usr/bin/git --git-dir="$P01_HOME_ROOT/.git" \
    show --no-textconv "$P01_COMMIT:$P01_SOURCE_PATH" > "$P01_CLIENT_DIR/$P01_SOURCE_PATH" || exit 1
  printf '%s  %s\n' "$P01_SOURCE_HASH" "$P01_CLIENT_DIR/$P01_SOURCE_PATH" | /usr/bin/sha256sum -c - || exit 1
  /usr/bin/chmod 0400 "$P01_CLIENT_DIR/$P01_SOURCE_PATH" || exit 1
done <<'P01_SOURCE_MANIFEST'
0aead560593cd30d4e0f2d45f1a7a69a2ac7c1dd032c3abca6c1c6270daf861b infra/03-security/openbao/scripts/protected-maintenance.py
e3990624265db39a4b3ffaaaf6910800492559cb8ae41e25dae4672fc854389e infra/03-security/openbao/scripts/protected-token-operations.py
e9a1c8cae939553a81228f20d2db9b609a5fa05b72e3e62047f826f13a82f8df infra/03-security/openbao/scripts/protected-raft-snapshot.py
48ff7d0e0ee6e39b00c5105df5fa20891b70ac5e0e820715aad0b675ab028868 infra/03-security/openbao/scripts/protected-snapshot-archive.py
fd266cdd46d950cc8d6cc8704497fd1454bd51c47f1c4b071b24cfbf79bba724 infra/03-security/openbao/scripts/protected-snapshot-custody.py
b8ca7119aa7bb877ab5fdd713499e4045751a1b8de108a76636c1c942cfd47b7 infra/03-security/openbao/scripts/protected-semantic-restore.py
b5aa92bdf528eb92993fc46061ead65b72bf71efe30182cca7cc5b5706ab396e infra/03-security/openbao/scripts/protected-semantic-execution.py
1aa658e05aee76127c7961abd218020fe6a319fd26253c78ecefb3ae99d4b622 infra/03-security/openbao/config/policies/backup-snapshot.hcl
2f5f75a9709e3a12375d734e4ac3d4e2be04fef73b306411269bed7882275fb8 infra/03-security/openbao/scripts/protected-renderer-roles.py
62d6c50034e680a3dfc8a269386c9f579f30f1e5dd0c59c7cda1855b4966088f infra/03-security/openbao/config/policies/renderer.hcl
0ab86b526e0506b658184e0be20a9713a737262f921f1019f2f38609c394d3e5 infra/03-security/openbao/config/policies/renderer-issuer.hcl
a42f0b23de31acbeaf3c88761ebc2ba5a696fbdfcfe6667062ed864e9998a7a5 infra/03-security/openbao/config/policies/renderer-cleanup.hcl
a320abe863edb3503c262e7549e2737927316040028b166768830d4ccb4224d8 infra/03-security/openbao/config/policies/operator.hcl
eae658bad15ee37fdc8139b6846666a724e0222424924440550fa45e24223bcf infra/03-security/openbao/scripts/protected-restore-inputs.py
4a1052b4e888e5e0c5b025db7f6447f4719264343abc8f67e0c17fc3269e3a0f infra/03-security/openbao/config/renderer-issuer-token-role.json
bceb1e97853f173b5011f1af34033d01c07309e582137d0e67f85ae33b9eb17e infra/03-security/openbao/config/renderer-cleanup-token-role.json
e0dafc929bd037ef7910c04ee5ec343566ef7000ed7172032be3bfd95cabeb11 infra/03-security/openbao/config/renderer-role.json
7b9e99bb274737033156e6d973723f76b5e101ed3a2dc69bc3b228019bc7dd43 infra/03-security/openbao/scripts/owner-window.sh
68c20addfcfab05118c75ff5f0b25330743c82f7f7f1305f26b3f0fe65652d50 infra/03-security/openbao/config/policies/prometheus.hcl
6f540d8fea0d460233758072bcce4baa2e48b63543606a9492088f92f0b82e8a infra/03-security/openbao/scripts/k8s-writers.sh
f6d5291364894a10ec32fe8294d7116a8f676a50fefbb73d97b6f2627bee0036 infra/03-security/openbao/scripts/native-tls-probes.sh
011f629f12db5b61c23e1f8be4651402bf2bacc4f958bdd59611ccf688ebd2f1 infra/03-security/openbao/scripts/audit-hmac-check.sh
P01_SOURCE_MANIFEST
# Only now, with every pin checked, does the window learn these paths.
declare -p P01_CLIENT_DIR P01_RUNTIME_DIR P01_COMMIT P01_SCRIPT_DIR >>"$XDG_RUNTIME_DIR/p01-window.vars" || exit 1
ok=1
echo "bootstrap ok: $P01_SCRIPT_DIR"
