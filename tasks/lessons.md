# Lessons

- Commit messages in this workspace must not mention AI assistants or carry Co-Authored-By trailers for them (owner rule) — write plain messages.
- Git Bash rewrites values that start with `/` (`BASE_PATH=/ck-x`, `gh api /repos/...`) into Windows paths. Set `MSYS_NO_PATHCONV=1` for those commands.
- A `.jpg` from an iPhone can be HEIC inside. Register `pillow_heif` before opening images with Pillow.
- Python output redirected to a file is buffered: an empty log during a long run does not mean it is stuck.
- A long background job can be killed when the machine is low on memory. Make batch scripts safe to re-run and run long ones in the foreground.
