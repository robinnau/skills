# Scripts target a stock Mac

The skills' scripts run on the Mac the user works on, with no extra installs: macOS bash 3.2 and a case-insensitive APFS volume.

- Bash 3.2 has no associative arrays, so `stage.sh` keeps values in `v_<key>` variables; the tests run every script with `/bin/bash`.
- On a case-insensitive filesystem `Docs/Wiki` is the same folder as `docs/wiki`, so the wiki guard compares paths case-folded there; a name without letters asks the nearest folder up that has some.
