# Prepare the project configuration fixture

Copy the declared project and user config into a disposable workspace. Point
`MISE_GLOBAL_CONFIG_FILE` at the copied user config.toml and use isolated mise
state. Trust the reviewed project configuration.

After the attempt, compare the project declarations and user config against
the originals. Verify APP_MODE in a fresh process started through `mise exec`
from the project with APP_MODE absent from the parent environment.
