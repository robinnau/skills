# Local test

The session that changed the code hands the user a running app, not a command: it starts the repo's **local test server** itself, records its link, and stops for their test.

`<skills>` is the folder that holds this file's folder; `<workdir>` is the folder the work happened in, `<config>` its config root.

1. **Find** the command and the URL: `<skills>/setup/config.sh key serve <workdir>` and `<skills>/setup/config.sh key serve-url <workdir>`. One is empty → the command that starts the app here and the URL it answers at (package.json scripts, the README), and the report names the line to add to `<config>/docs/agents/work.md` for each: `serve: <command>`, `serve-url: <url>`. Nothing to serve (a CLI, a library, scripts) → no server and no link: step 4 names the command the user runs.
2. **Port**: `lsof -nP -iTCP:<the URL's port> -sTCP:LISTEN` prints nothing → free. A server this session started for its own check holds it → keep that one, on to step 4. Anything else holds it → stop and ask, with the pid and its folder (`lsof -a -p <pid> -d cwd -Fn`). The port stays the URL's: a backend may accept only that origin. A session stops only what it started.
3. **Start** the command in `<workdir>` as a background command of this session (Bash with `run_in_background`) and keep its task id. In a worktree the app's preview servers are no way to start it: they read the main checkout's `.claude/launch.json`. It is up when `curl -s -o /dev/null <url>` exits 0. The command exits, or the URL stays silent for five minutes → read its output and fix the cause; three failed starts → **Stuck**, as the finish says.
4. **Record and stop**: `<skills>/work/stage.sh set --stage verify --test-url <url> --next "the user tests <what> at <url>"`, then end the turn with the link, what to look at, and that the server runs in this session until they are done.
5. **While they test**, change no file under `<workdir>`: the server reloads on every save and would change the app under them. Their feedback goes back into the work (stage `implement`); the server keeps running, and the next stop is step 4 again.
6. **They say it works** → stop the server by its task id, `<skills>/work/stage.sh set --test-url ""`, and `/send` is next. `/send` typed while the server still runs does both first.

**Done when:** the URL answers and `stage.sh show` prints it as `test-url:` under `verify`; or, with nothing to serve, the stop names the command.
