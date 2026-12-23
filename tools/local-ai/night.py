#!/usr/bin/env python3
"""A free model on this computer writes tests overnight and opens draft pull requests for review.

    night.py --work FOLDER [--hours 8 | --until 07:00] [--jobs 100]

FOLDER is the build station's folder; everything of ours is in FOLDER/ai. jobs.json says what there is to do.
The model only reads a copy of the repository of its own and writes one new file in it: no shell, no web, no git.
This program does the rest: it runs the tests, throws away a job that touched any other file than its own, and pushes
only to a new branch local-ai/JOB, never to main. A job whose branch exists is not done again.
A file FOLDER/ai/stop ends it. Ends with 10 when the build station was running and should be started again.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "unreal"))
import station  # noqa: E402
import watch  # noqa: E402

PORT = 8089
MODEL = "ggml-org/Qwen4-35B-A3B-GGUF:Q4_K_M"
BRANCH = "local-ai/"
TRIES = 3
# Guessing the next words ahead (draft-mtp) stays off: it crashes this model on CUDA now and then, and a crash ends
# the night (llama.cpp issue 33673).
CACHE = ["--flash-attn", "on", "--cache-type-k", "q8_0", "--cache-type-v", "q8_0"]
BIG_CARD = 15000  # MiB; a 16 GB card says about 16380
# A test of a game rule needs none of these, and with them it could reach the rest of the computer when it is run.
# Of std only these; anything else of it, also under another name or through a *, is refused.
REACHES_OUT = re.compile(r"\bstd\b(?!\s*::\s*(borrow|cmp|collections|convert|fmt|iter|num|ops|str|string|vec)\b)"
                         r"|\br#|/\*|\bmacro_rules\b|\bunsafe\b|\bextern\b|\b(include\w*|env|option_env|asm)\s*!"
                         r"|#\s*!?\s*\[\s*path\b|\bmod\s+\w+\s*;")


class Stopped(Exception):
    pass


def card_memory():
    """MiB of the largest Nvidia card, 0 when nobody can say."""
    try:
        said = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                              capture_output=True, text=True, timeout=30, check=True).stdout
        return max(int(line) for line in said.split())
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


def plan(memory):
    """(context, settings to try in turn) for a card of that many MiB. The first is the fast one, the second is for
    a llama.cpp that doesn't know a word of it."""
    if memory >= BIG_CARD:
        # llama.cpp itself fills the card and leaves the rest of the model's parts in the computer's memory.
        return 131072, [["--fit", "on", *CACHE], []]
    # A small card holds only the parts that are always at work.
    return 65536, [["-ngl", "99", "-cmoe", "--fit", "off", "-ot", "per_layer_token_embd=CPU", *CACHE], []]


def config(file, port=PORT, context=65536):
    """OpenCode's: our server, reading in the copy it works in, and writing the job's one file, nothing else."""
    one = {"*": "deny", file: "allow", file.replace("/", "\\"): "allow"}
    return {
        "$schema": "https://opencode.ai/config.json",
        "autoupdate": False,
        "share": "disabled",
        "model": "local/qwen",
        "small_model": "local/qwen",
        "provider": {"local": {
            "npm": "@ai-sdk/openai-compatible",
            "options": {"baseURL": f"http://127.0.0.1:{port}/v1", "apiKey": "none"},
            "models": {"qwen": {"limit": {"context": context, "output": 16384}}},
        }},
        "permission": {
            "*": "deny", "read": "allow", "glob": "allow", "grep": "allow", "list": "allow",
            "edit": one, "write": one,
            "external_directory": "deny",
        },
    }


def brief(job):
    reading = ", ".join(job["read"])
    return f"""Write tests for the Rust crate in crates/{job["crate"]}.

Create exactly one new file: {job["file"]}
Change no other file. You cannot run commands; after you finish, the tests are run for you and you get the errors.

What to test: {job["what"]}
Read these first: {reading}. Read the crate's lib.rs and its Cargo.toml too.

Rules:
- Of std only collections, cmp, convert, fmt, iter, num, ops, str, string, vec and borrow. No /* */ comments,\n  no raw strings, no macro_rules, unsafe, include! or modules in other files.
- At least {job["least"]} #[test] functions, each checking one behaviour with exact expected values taken from the code.
- Use only the crate's public items and the crates it already depends on. No new dependencies.
- No #[ignore], no HashMap or HashSet, no floats, no clock, no random numbers other than ff_base's.
- No test that would still pass if the behaviour were broken.
- If the code itself looks wrong, don't write a test that agrees with it: leave that case out and put a line
  starting with "// BUG:" at the top of the file that says what you saw.
- The first line of the file is a //! comment that says what the file tests."""


def outside(changed, allowed):
    return sorted(set(changed) - {allowed})


def weak(text, least):
    """Why this is no answer to the job, whatever the compiler says."""
    code = re.sub(r"//[^\n]*", "", text)
    count = len(re.findall(r"#\[test\]", code))
    if count < least:
        return f"{count} tests, at least {least} are asked for"
    if re.search(r"#\[\s*(ignore|cfg)\b", code):
        return "a test is switched off with #[ignore] or #[cfg]"
    if REACHES_OUT.search(text):  # comments too: taking them out can take code with them
        return ("tests may use of std only collections and other plain things, and no /* */, r#, macro_rules, "
                "unsafe, include! or modules in other files")


class Night:
    def __init__(self, work, end, port=PORT, agent=None, pull_request=None):
        self.work = Path(work).resolve()
        self.ai = self.work / "ai"
        self.repo = self.ai / "repo"
        self.end, self.port = end, port
        self.file = ""  # of the job in work
        self.context = 65536  # serve() raises it on a larger card
        self.agent = agent or self.opencode
        self.pull_request = pull_request or self.gh
        (self.ai / "log").mkdir(parents=True, exist_ok=True)

    def say(self, text):
        line = f"{time.strftime('%H:%M:%S')} {text}"
        print(line, flush=True)
        with (self.ai / "log" / "night.txt").open("a", encoding="utf-8") as file:
            file.write(line + "\n")

    def left(self):
        if (self.ai / "stop").exists():
            raise Stopped
        return self.end - time.time()

    def run(self, command, minutes, log, env=None, folder=None):
        """The end of what it said, and whether it succeeded. Ends it when time is up or somebody says stop."""
        with open(log, "wb") as out:
            child = subprocess.Popen([str(word) for word in command], cwd=folder or self.repo, stdout=out,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env,
                                     start_new_session=os.name != "nt")
            until = time.monotonic() + minutes * 60
            try:
                while child.poll() is None:
                    if time.monotonic() > until:
                        station.stop(child)
                        break
                    self.left()
                    time.sleep(1)
            finally:
                if child.poll() is None:
                    station.stop(child)
        said = Path(log).read_bytes()[-5000:].decode("utf-8", "replace")
        return child.returncode == 0, said

    def git(self, *words):
        return station.git("-c", f"core.hooksPath={os.devnull}", *words, folder=self.repo)

    def fresh(self):
        self.git("reset", "--quiet", "--hard")
        self.git("clean", "-xdfq")
        self.git("checkout", "--quiet", "--force", "--detach", "origin/main")

    def changed(self):
        """Every file that differs, also the ones git would rather not mention."""
        said = subprocess.run(["git", "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all",
                               "--ignored"], cwd=self.repo, check=True, capture_output=True).stdout.decode()
        return [entry[3:] for entry in said.split("\0") if entry]

    def environment(self):
        """Without whatever would let a program on this computer write to GitHub."""
        env = {key: value for key, value in os.environ.items()
               if not re.search(r"TOKEN|SECRET|PASSWORD|API_KEY", key, re.I)}
        env["CARGO_TARGET_DIR"] = str(self.ai / "target")
        return env

    def opencode(self, prompt, again, log):
        home = self.ai / "home"
        home.mkdir(exist_ok=True)
        (self.ai / "opencode.json").write_text(json.dumps(config(self.file, self.port, self.context), indent=2), "utf-8")
        # A home of its own: it would read the person's own instructions and settings, and those of Claude.
        env = self.environment() | {
            "HOME": str(home), "USERPROFILE": str(home), "OPENCODE_DISABLE_CLAUDE_CODE": "1",
            "OPENCODE_CONFIG": str(self.ai / "opencode.json"), "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
            "XDG_CONFIG_HOME": str(home / "config"), "XDG_DATA_HOME": str(home / "data"),
            "XDG_STATE_HOME": str(home / "state"), "XDG_CACHE_HOME": str(home / "cache"),
        }
        program = self.ai / "bin" / "opencode" / ("opencode.exe" if os.name == "nt" else "opencode")
        more = ["--continue"] if again else []
        self.run([program, "run", "--pure", "--dir", self.repo, "-m", "local/qwen", *more, prompt], 45, log,
                 env | {"PWD": str(self.repo)})  # it takes PWD for where it is, not the folder it is started in
        if not self.healthy():
            raise RuntimeError(f"the model stopped answering, see {self.ai / 'log' / 'model.txt'}")

    def tests(self, job, log):
        """None when the crate is green, else what is wrong."""
        for words, minutes in ((["cargo", "test", "-p", f"ff-{job['crate']}", "--quiet"], 40),
                               (["cargo", "clippy", "-p", f"ff-{job['crate']}", "--tests", "--quiet", "--", "-D",
                                 "warnings"], 30)):
            good, said = self.run(words, minutes, log, self.environment())
            if not good:
                return f"`{' '.join(words)}` failed:\n{said[-4000:]}"

    def judge(self, job, log):
        """(what is wrong, may it try again)"""
        stray = outside(self.changed(), job["file"])
        if stray:
            return f"it changed other files: {', '.join(stray[:5])}", False
        file = self.repo / job["file"]
        if not file.is_file() or file.is_symlink():
            return f"{job['file']} was not written", True
        why = weak(file.read_text("utf-8", "replace"), job["least"])
        if why:
            return why, True
        subprocess.run(["rustfmt", "--edition", "2021", str(file)], cwd=self.repo, capture_output=True)
        return self.tests(job, log), True

    def gh(self, job, branch, body):
        subprocess.run(["gh", "pr", "create", "--draft", "--base", "main", "--head", branch,
                        "--title", f"Local model: tests for {job['id']}", "--body", body],
                       cwd=self.repo, check=True, capture_output=True, text=True)

    def taken(self, job):
        return bool(self.git("ls-remote", "origin", f"refs/heads/{BRANCH}{job['id']}"))

    def do(self, job):
        """How the job ended, one word or a sentence."""
        log = self.ai / "log" / f"{job['id']}.txt"
        self.fresh()
        self.file = job["file"]
        if (self.repo / job["file"]).exists():
            return "there already"
        wrong = self.tests(job, log)
        if wrong:
            return "not started: the crate is not green on this computer"
        prompt = brief(job)
        for attempt in range(TRIES):
            if self.left() < 600:
                return "out of time"
            self.say(f"{job['id']}: try {attempt + 1}")
            self.agent(prompt, attempt > 0, log)
            wrong, again = self.judge(job, log)
            if not wrong:
                break
            self.say(f"{job['id']}: {wrong.splitlines()[0]}")
            if not again:
                return f"thrown away: {wrong}"
            prompt = f"Not done yet. {wrong}\nFix {job['file']} only."
        else:
            return "given up"
        stray = outside(self.changed(), job["file"])  # the tests themselves may have written something
        if stray:
            return f"thrown away: the tests wrote {', '.join(stray[:5])}"
        branch = BRANCH + job["id"]
        bugs = [line for line in (self.repo / job["file"]).read_text("utf-8").splitlines() if line.startswith("// BUG:")]
        self.git("add", "--", job["file"])
        now = f"{int(time.time())} +0000"  # not the computer's time zone
        subprocess.run(["git", "-c", f"core.hooksPath={os.devnull}", "-c", "user.name=local-ai", "-c",
                        "user.email=local-ai@invalid", "-c", "commit.gpgsign=false", "commit", "--quiet", "--no-verify",
                        "-m", f"Tests for {job['id']}, written by a local model"], cwd=self.repo, check=True,
                       capture_output=True, env=os.environ | {"GIT_AUTHOR_DATE": now, "GIT_COMMITTER_DATE": now})
        self.git("push", "--quiet", "origin", f"HEAD:refs/heads/{branch}")
        body = (f"Written by a local model ({MODEL}), not yet reviewed. Do not merge before a review.\n\n"
                f"Job: {job['what']}\n\nGreen on the computer that wrote it: cargo test and clippy for ff-{job['crate']}."
                + ("\n\nIt noticed:\n" + "\n".join(bugs[:10]) if bugs else ""))
        try:
            self.pull_request(job, branch, body)
        except (OSError, subprocess.CalledProcessError) as error:
            return f"pushed to {branch}, but no pull request: {getattr(error, 'stderr', error)}"
        return "pull request opened"

    def fetch(self, repository=station.REPOSITORY):
        if not (self.repo / ".git").is_dir():
            station.git("clone", "--quiet", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", repository,
                        self.repo)
        self.git("fetch", "--quiet", "--prune", "origin")
        self.fresh()

    def work_through(self, jobs, most):
        results = watch.get(self.ai / "state.json", {})
        done = 0
        for job in jobs:
            if done >= most or self.left() < 1800:
                break
            if job["id"] in results or self.taken(job):
                continue
            try:
                result = self.do(job)
            except subprocess.CalledProcessError as error:
                result = f"broke off: {error}"
            self.say(f"{job['id']}: {result}")
            if not result.startswith(("out of time", "broke off", "not started")):
                results[job["id"]] = result
                watch.put(self.ai / "state.json", results)
                done += 1
        self.say(f"Night over: {done} jobs.")

    def healthy(self):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=5) as answer:
                return answer.status == 200
        except OSError:
            return False

    def serve(self):
        """Starts the model. The first time it is downloaded, about 34 GB."""
        program = self.ai / "bin" / "llama" / ("llama-server.exe" if os.name == "nt" else "llama-server")
        env = self.environment() | {"LLAMA_CACHE": str(self.ai / "models")}
        log = self.ai / "log" / "model.txt"
        memory = card_memory()
        self.context, settings = plan(memory)
        self.say(f"graphics card: {f'{memory} MiB' if memory else 'unknown'}, context {self.context}")
        for extra in settings:
            command = [program, "-hf", MODEL, "--no-mmproj", "-c", self.context, "--jinja", "--host", "127.0.0.1",
                       "--port", self.port, *extra]
            out = open(log, "wb")
            child = subprocess.Popen([str(word) for word in command], stdout=out, stderr=subprocess.STDOUT, env=env,
                                     start_new_session=os.name != "nt")
            self.say(f"starting the model; the first time it is downloaded first (see {log.name})")
            while child.poll() is None:
                if self.healthy():
                    return child
                if self.left() < 0:
                    station.stop(child)
                    raise Stopped
                time.sleep(5)
            self.say("the model did not start" + (", trying with fewer settings" if extra else ""))
        raise RuntimeError(f"the model does not start, see {log}")


def take_the_computer(work):
    """The build station and the model don't fit side by side. Returns its lock and whether it was running."""
    held = watch.lock(work)
    if held:
        return held, False
    (work / "stop").write_text("the night worker\n", "utf-8")
    print("Waiting for the build station to stop.")
    for _ in range(120):
        time.sleep(5)
        held = watch.lock(work)
        if held:
            (work / "stop").unlink(missing_ok=True)
            return held, True
    raise RuntimeError("the build station does not stop")


def end_time(hours, until, now=None):
    now = now or datetime.datetime.now()
    if not until:
        return (now + datetime.timedelta(hours=hours)).timestamp()
    clock = datetime.datetime.strptime(until, "%H:%M")
    end = now.replace(hour=clock.hour, minute=clock.minute, second=0, microsecond=0)
    return (end if end > now else end + datetime.timedelta(days=1)).timestamp()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--hours", type=float, default=8)
    parser.add_argument("--until")
    parser.add_argument("--jobs", type=int, default=100)
    words = parser.parse_args()
    work = words.work.resolve()
    (work / "ai").mkdir(parents=True, exist_ok=True)
    mine = watch.lock(work / "ai")
    if not mine:
        print("It is already running in another window.")
        return 1
    (work / "ai" / "stop").unlink(missing_ok=True)
    missing = [name for name in ("git", "cargo", "rustfmt", "gh") if not shutil.which(name)]
    if missing or subprocess.run(["gh", "auth", "status"], capture_output=True).returncode:
        print(f"Not ready: {'missing ' + ', '.join(missing) if missing else 'not signed in at GitHub (gh auth login)'}."
              " Run tools/local-ai/setup.ps1.")
        return 1
    watch.windows_manners()
    station_lock, was_running = take_the_computer(work)
    server = None
    try:
        night = Night(work, end_time(words.hours, words.until))
        night.fetch()
        server = night.serve()
        night.work_through(json.loads((night.repo / "tools/local-ai/jobs.json").read_text("utf-8"))["jobs"], words.jobs)
    except (Stopped, KeyboardInterrupt):
        print("Stopped.")
    except Exception as error:  # the build station is started again all the same
        print(f"Something went wrong: {error}")
        return 10 if was_running else 1
    finally:
        if server and server.poll() is None:
            station.stop(server)
        station_lock.close()
    return 10 if was_running else 0


if __name__ == "__main__":
    sys.exit(main())
