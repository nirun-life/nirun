# syntax=docker/dockerfile:1
# Image for one OpenUpgrade step of the 16.0 -> 19.0 migration (#212 part D).
# For rehearsals and the cutover only, never deployed.
# Build with build.sh, which passes the pins of <version>.env.
ARG ODOO_IMAGE

FROM scratch AS nirun
ARG NIRUN_REF
ADD https://github.com/nirun-life/nirun.git#${NIRUN_REF} /

FROM scratch AS openupgrade
ARG OPENUPGRADE_REF
ADD https://github.com/OCA/OpenUpgrade.git#${OPENUPGRADE_REF} /

FROM ${ODOO_IMAGE}
ARG OPENUPGRADELIB_REF
ARG OPENUPGRADELIB_VERSION
ARG BASE_USER_ROLE_VERSION

USER root
COPY --from=openupgrade / /opt/openupgrade/
COPY --from=nirun / /opt/nirun/

# Ignored by the older pip of the 17.0 image
ENV PIP_BREAK_SYSTEM_PACKAGES=1
RUN pip3 install --no-cache-dir -r /opt/nirun/requirements.txt
# The source archive has no git metadata for setuptools_scm to read
RUN SETUPTOOLS_SCM_PRETEND_VERSION=${OPENUPGRADELIB_VERSION} \
    pip3 install --no-cache-dir \
    https://github.com/OCA/openupgradelib/archive/${OPENUPGRADELIB_REF}.tar.gz
# --no-deps: the wheel requires the "odoo" package, which the image already has.
# --target: a directory of its own for addons_path.
RUN pip3 install --no-cache-dir --no-deps --target /opt/oca \
    "odoo-addon-base_user_role==${BASE_USER_ROLE_VERSION}"

# Private modules (nirun-dop, nirun-3rd-party) are never part of this public
# image: mount them in /mnt/extra-addons or add them in a private image.
# nirun's upgrade_path (19.0 only) goes after OpenUpgrade's own scripts
RUN upgrade_path=/opt/openupgrade/openupgrade_scripts/scripts; \
    if [ -d /opt/nirun/upgrade_path ]; then \
        upgrade_path="$upgrade_path,/opt/nirun/upgrade_path"; \
    fi; \
    printf '%s\n' \
    '[options]' \
    'addons_path = /opt/openupgrade,/opt/oca/odoo/addons,/opt/nirun,/mnt/extra-addons' \
    "upgrade_path = $upgrade_path" \
    'server_wide_modules = base,web,openupgrade_framework' \
    'data_dir = /var/lib/odoo' \
    > /etc/odoo/odoo.conf
USER odoo
