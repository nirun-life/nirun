#!/usr/bin/env bash
# Upgrade a sample 16.0 database to 19.0 with the images of build.sh, and check
# after each step that the data survived (compare.py).
# Sample data only: never point this at a copy of production.
set -euo pipefail

# The base image of the 16.0 Dockerfile (amd64 only)
SOURCE_IMAGE=nirun/odoo:16.0@sha256:92b82fa30208a8a71fa3d6f02edfb67031c3e6d9ec41fa7ceded7096010b3e71
NIRUN_16_REF=fab7f8261bfdde4c2496d283e9c8caf7164f926f
BASE_USER_ROLE_16=16.0.1.4.5.1
# ni_practitioner_role brings the OCA dependency (base_user_role) into the run
MODULE=ni_questionnaire,ni_practitioner_role
DB=smoke
here=$(cd "$(dirname "$0")" && pwd)

work=$(mktemp -d "${TMPDIR:-/tmp}/nirun-smoke.XXXXXX")
run_id=nirun-smoke-$$
# Random, for the throwaway database of this run only
db_pw=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
cleanup() {
    docker rm -f "$run_id-db" >/dev/null 2>&1 || true
    docker volume rm "$run_id-data" >/dev/null 2>&1 || true
    docker network rm "$run_id" >/dev/null 2>&1 || true
    rm -rf "$work"
}
trap cleanup EXIT

docker network create "$run_id" >/dev/null
docker volume create "$run_id-data" >/dev/null
# Throwaway database on a private network, removed on exit
docker run -d --name "$run_id-db" --network "$run_id" \
    -e POSTGRES_USER=odoo -e "POSTGRES_PASSWORD=$db_pw" -e POSTGRES_DB=postgres \
    postgres:16 >/dev/null
until docker exec "$run_id-db" pg_isready -h 127.0.0.1 -U odoo >/dev/null 2>&1; do
    sleep 2
done

curl -sSfL "https://github.com/nirun-life/nirun/archive/$NIRUN_16_REF.tar.gz" |
    tar -xz -C "$work"
mv "$work/nirun-$NIRUN_16_REF" "$work/nirun"
# One copy of the snapshot tool for every version
cp "$here/../migration_snapshot.py" "$here/uom_ratio.py" "$work/"
chmod -R a+rX "$work"
# The containers write the snapshots, and the odoo uid differs between images
mkdir -m 777 "$work/out"

run() { # run <image> [docker options] -- <command>
    local image=$1 opts=()
    shift
    while [ "$1" != -- ]; do
        opts+=("$1")
        shift
    done
    shift
    docker run --rm -i --network "$run_id" -v "$run_id-data:/var/lib/odoo" \
        -e HOST="$run_id-db" -e USER=odoo -e PASSWORD="$db_pw" \
        ${opts[@]+"${opts[@]}"} "$image" "$@"
}

check() { # check <log> <step>
    if grep -E ' (ERROR|CRITICAL) ' "$1"; then
        echo "::error::$2: errors in the log"
        exit 1
    fi
    pending=$(docker exec "$run_id-db" psql -U odoo -d "$DB" -Atc \
        "SELECT name || ':' || state FROM ir_module_module
          WHERE state NOT IN ('installed', 'uninstalled', 'uninstallable')")
    if [ -n "$pending" ]; then
        echo "::error::$2: modules left in a pending state: $pending"
        exit 1
    fi
    echo "$2: OK"
}

# 16.0: the sample database
run "$SOURCE_IMAGE" --platform linux/amd64 -v "$work/nirun:/mnt/nirun:ro" \
    -v "$work:/mnt/tools:ro" -v "$work/out:/mnt/out" -- bash -ec "
    pip3 install --quiet --user -r /mnt/nirun/requirements.txt
    pip3 install --quiet --no-deps --target /tmp/oca \
        odoo-addon-base_user_role==$BASE_USER_ROLE_16
    # This image runs Odoo from a source tree, without an odoo command
    odoo() { python /opt/odoo/odoo-bin "\$@"; }
    args='--db_host=$run_id-db --db_user=odoo --db_password=$db_pw -d $DB
        --addons-path=/opt/odoo/addons,/tmp/oca/odoo/addons,/mnt/nirun'
    odoo \$args -i $MODULE --without-demo=all --stop-after-init
    odoo shell \$args --no-http < /mnt/nirun/.tools/migration_sample_data_p1.py
    odoo \$args -u all --stop-after-init
    SNAPSHOT_DETAIL=1 SNAPSHOT_OUT=/mnt/out/snap-16.json \\
        odoo shell \$args --no-http --log-level=warn < /mnt/tools/migration_snapshot.py
    UOM_OUT=/mnt/out/uom-16.json \\
        odoo shell \$args --no-http --log-level=warn < /mnt/tools/uom_ratio.py
" 2>&1 | tee "$work/16.log"
check "$work/16.log" 16.0

for version in 17.0 18.0 19.0; do
    image=nirun-rehearsal:$version
    # The odoo user does not have the same uid in every Odoo image
    run "$image" --user root --entrypoint chown -- -R odoo:odoo /var/lib/odoo
    run "$image" -- odoo -d "$DB" --update all --stop-after-init --no-http \
        2>&1 | tee "$work/$version.log"
    check "$work/$version.log" "$version"

    major=${version%.0}
    run "$image" -v "$work/out:/mnt/out" -e SNAPSHOT_DETAIL=1 \
        -e "SNAPSHOT_OUT=/mnt/out/snap-$major.json" -- \
        odoo shell -d "$DB" --no-http --log-level=warn <"$work/migration_snapshot.py"
    run "$image" -v "$work/out:/mnt/out" -e "UOM_OUT=/mnt/out/uom-$major.json" -- \
        odoo shell -d "$DB" --no-http --log-level=warn <"$work/uom_ratio.py"
    python3 "$here/compare.py" "$work/out" "$version"
done
