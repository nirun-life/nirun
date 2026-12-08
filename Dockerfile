# Base image: the official Odoo 19.0 image until nirun/odoo:19.0 exists (#212 part A).
# Then build with --build-arg BASE_IMAGE=nirun/odoo:19.0, or change the default below.
ARG BASE_IMAGE=odoo:19.0
FROM ${BASE_IMAGE}

LABEL org.opencontainers.image.title="nirun" \
      org.opencontainers.image.description="A health management system for healthcare providers" \
      org.opencontainers.image.source="https://github.com/nirun-life/nirun" \
      org.opencontainers.image.vendor="Nirun Project, NSTDA"

USER root

# Nirun addons into extra-addons, and their Python dependencies.
# The 19.0 image's Python is managed by the OS (PEP 668), hence --break-system-packages.
COPY . /mnt/extra-addons
RUN pip3 install --no-cache-dir --break-system-packages -r /mnt/extra-addons/requirements.txt

HEALTHCHECK --start-period=120s --start-interval=15s \
  CMD curl --fail http://localhost:8069/web/health || exit 1

USER odoo
