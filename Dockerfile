# Base image: the official Odoo 19.0 image until nirun/odoo:19.0 exists (#212 part A).
# Then build with --build-arg BASE_IMAGE=nirun/odoo:19.0, or change the default below.
ARG BASE_IMAGE=odoo:19.0
FROM ${BASE_IMAGE}

LABEL org.opencontainers.image.title="nirun" \
      org.opencontainers.image.description="A health management system for healthcare providers" \
      org.opencontainers.image.source="https://github.com/nirun-life/nirun" \
      org.opencontainers.image.vendor="Nirun Project, NSTDA"

USER root

# Thai runtime (#212 part B): th_TH locale, Bangkok time for OS tools, and Thai fonts.
# LANG stays as the base image sets it. Noto Sans Thai is the fallback for Thai text in PDF
# reports: wkhtmltopdf misplaces the upper vowels of the TLWG fonts at report sizes.
# Laksaman (TH Sarabun New compatible) stays for documents that ask for it by name.
ENV TZ=Asia/Bangkok
RUN apt-get update \
  && apt-get install -y --no-install-recommends locales tzdata fonts-noto-core fonts-tlwg-laksaman \
  && printf '%s\n' '<?xml version="1.0"?>' '<!DOCTYPE fontconfig SYSTEM "fonts.dtd">' '<fontconfig>' \
    '  <match target="pattern">' \
    '    <edit name="family" mode="append" binding="strong"><string>Noto Sans Thai</string></edit>' \
    '  </match>' '</fontconfig>' > /etc/fonts/conf.d/99-nirun-thai.conf \
  && fc-cache -f \
  && locale-gen en_US.UTF-8 th_TH.UTF-8 \
  && ln -snf "/usr/share/zoneinfo/$TZ" /etc/localtime \
  && echo "$TZ" > /etc/timezone \
  && rm -rf /var/lib/apt/lists/*

# Nirun addons into extra-addons, and their Python dependencies.
# The 19.0 image's Python is managed by the OS (PEP 668), hence --break-system-packages.
COPY . /mnt/extra-addons
RUN pip3 install --no-cache-dir --break-system-packages -r /mnt/extra-addons/requirements.txt

HEALTHCHECK --start-period=120s --start-interval=15s \
  CMD curl --fail http://localhost:8069/web/health || exit 1

USER odoo
