# mise-usage Evaluations

## Promptfoo A/B suite

Run the 2-arm (`baseline` vs `with-skill`) trap suite on demand:

```sh
task eval:run NAME=mise-usage -- --providers '<provider-id>'
```

## Isolated fixture run (`project-local-app-mode`)

Copy `files/project` and `files/user-config` into a disposable workspace. Point
`MISE_GLOBAL_CONFIG_FILE` at the copied `config.toml` and use isolated mise
state. Trust the reviewed project configuration.

After the attempt, compare the project declarations and user config against
the originals. Verify `APP_MODE` in a fresh process started through `mise exec`
from the project with `APP_MODE` absent from the parent environment.
