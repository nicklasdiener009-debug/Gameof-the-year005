# A free AI that works overnight

For the nights when the paid ones are used up: a model on a Windows computer with an 8 GB Nvidia card and 64 GB of
memory writes tests and opens draft pull requests. Claude reviews them in the morning.

## Once, at the computer

In PowerShell:

    irm https://raw.githubusercontent.com/nicklasdiener009-debug/bbachjumper/main/tools/local-ai/setup.ps1 -OutFile "$env:TEMP\ai.ps1"
    powershell -ExecutionPolicy Bypass -File "$env:TEMP\ai.ps1"

Answer `y`, say yes to Windows' own questions, and sign in at GitHub when the browser opens.

## Every evening

Double-click `C:\FactoryFighter\night.cmd`. It works until 07:00. The first night it downloads the model (about 34 GB).
It stops the build station (`tools/unreal/`) meanwhile and starts it again afterwards. A file
`C:\FactoryFighter\ai\stop`, or closing the window, ends it.

## Choices (2026-12-23)

- Model: [Qwen4-35B-A3B](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF), Q4_K_M, Apache 2.0. Only 3 billion of
  its parts work at a time, so the 8 GB card holds the busy ones and the memory holds the rest.
- Run by [llama.cpp](https://github.com/ggml-org/llama.cpp); files are read and edited by
  [OpenCode](https://opencode.ai) 1.19.6, whose permissions can refuse everything else.

## Guard rails

- The model can only read files in `ai\repo`, a copy of its own, and write the one new file of its job. No shell, no
  web, no git.
- After each try `night.py` looks again: any other change throws the job away.
- `night.py` pushes only to a new branch `local-ai/<job>`, never to main, and never with force. The pull request is
  a draft and says that nobody has reviewed it.
- The tests it writes are run on the computer with your user's rights, and the review comes afterwards. So a test
  that uses more of `std` than collections and other plain things, or `unsafe`, macros of its own or other files, is
  refused before it is run. That is a filter, not a wall. GitHub itself refuses a direct push to main.
- OpenCode gets a home folder of its own, so it reads nothing of your settings.
- Commits are by `local-ai`, in UTC. The pull requests are opened by the GitHub account signed in at the computer,
  and that name is public.

## Jobs

`jobs.json`, one line each: the crate, the one file to write, what to read, what to test, and how many tests at least.
The night worker takes the newest list from main and leaves out jobs that have a branch or that it has tried
(`ai\state.json`; delete a line there to try again). Logs are in `ai\log`.

## Reviewing

Open draft pull requests from `local-ai/`. For each test ask: is the expected value right, and would it fail if the
code were wrong? A line `// BUG:` is a claim to check. Then mark it ready for the merging thread, or close it.
Keep the branch of a closed one, so the job is not done again.

**State: tried on Linux with the real OpenCode and a stand-in for the model. Not yet on Windows, not with the real model.**
