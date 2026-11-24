# Taskfile schema field guide

Use the [Taskfile Schema Reference](https://taskfile.dev/docs/reference/schema) for exact field types and defaults.

## Compose tasks

Use `deps` for independent prerequisites that can run in parallel. Use task calls in `cmds` when a step needs the previous step's result. Give public tasks a `desc` and mark implementation-only tasks `internal: true`. Set `dir` when a tool must run in a specific directory.

```yaml
version: '3'

tasks:
  verify:
    desc: Build the application and smoke-test the binary
    cmds:
      - task: build
      - task: smoke-test

  build:
    desc: Build the application
    cmds:
      - go build -o bin/app ./cmd/app

  smoke-test:
    desc: Check that the built binary starts
    cmds:
      - ./bin/app --version
```

## Decide when work runs

| Field                     | Use it when                                                                                                             |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `sources` and `generates` | Input changes or a missing generated file should rerun a task. List the files the tool actually reads and writes.       |
| `status`                  | A command can establish whether the work is already current. A successful status command means the task can be skipped. |
| `if`                      | Absence is expected and should skip the task, such as a report step that only applies when a report exists.             |
| `preconditions`           | A missing prerequisite should fail with an actionable message.                                                          |
| `requires.vars`           | A named Task variable is a required input. Pass it as `NAME=value`.                                                     |

Use `method: none` when a task must run every time but uses `sources` to enumerate inputs. Use `.CLI_ARGS` for tasks that intentionally forward arguments after `--` to a native tool.
