# Rehearsal images (16.0 to 19.0)

Images that run one OpenUpgrade step each, for the migration rehearsal (#211) and the
cutover. They are never deployed.

| Image                  | Step        | Content                                                                           |
| ---------------------- | ----------- | --------------------------------------------------------------------------------- |
| `nirun-rehearsal:17.0` | 16.0 → 17.0 | official `odoo:17.0`, OpenUpgrade, openupgradelib, `base_user_role`, `nirun` 17.0 |
| `nirun-rehearsal:18.0` | 17.0 → 18.0 | the same for 18.0                                                                 |
| `nirun-rehearsal:19.0` | 18.0 → 19.0 | the same for 19.0, with `nirun`'s `upgrade_path/`                                 |

The pins are in `17.0.env`, `18.0.env` and `19.0.env`. After a clean rehearsal, freeze
them and record the image digests in the cutover runbook.

Not included:

- `nirun-dop` and `nirun-3rd-party` (private). Mount their modules in
  `/mnt/extra-addons` or add them in a private image built from these.

## Use

```bash
.tools/rehearsal/build.sh 17.0
.tools/rehearsal/build.sh 18.0
.tools/rehearsal/build.sh 19.0
.tools/rehearsal/smoke.sh   # sample database 16.0 -> 19.0, with data checks
```

With Colima, containers see only your home directory: set `TMPDIR` to a folder under it
for `smoke.sh`.

One step on a restored database, with `HOST`, `USER` and `PASSWORD` set as for the
official Odoo image and the filestore mounted in `/var/lib/odoo`:

```bash
docker run --rm -e HOST -e USER -e PASSWORD -v <filestore-volume>:/var/lib/odoo \
    nirun-rehearsal:17.0 odoo -d <db> --update all --stop-after-init
```

The `odoo` user may have another uid than in the image that wrote the filestore:
`chown -R odoo:odoo /var/lib/odoo` (as root) before the step.
