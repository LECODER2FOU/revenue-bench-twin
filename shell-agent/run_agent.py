"""shell-agent: a minimal looping agent for RevenueBench-style tasks.

Each turn the model replies with ONE ```bash block; we run it and show the output. It stops when the model replies
DONE with no code block, or after MAX_STEPS. Standard library only (no pip install needed in the sandbox).
"""
import argparse, json, os, re, subprocess, sys, time, urllib.error, urllib.request

BASE_URL = os.environ.get("AGENT_BASE_URL",
                          "https://gt354--ep-deepseek-v4-1-flash-1017-1-server.us-west.modal.direct/v1")
MAX_STEPS = int(os.environ.get("AGENT_MAX_STEPS", "150"))
CMD_TIMEOUT = 120
OUT_LIMIT = 5000
LOG_DIR = "/logs/shell-agent"

# The task image fakes the clock (libfaketime), which breaks TLS to the model API. Run our own process on the real
# clock, but give every shell command the task's clock back.
if os.environ.get("LD_PRELOAD") or os.environ.get("FAKETIME"):
    env = dict(os.environ)
    env["RB_SAVED_LD_PRELOAD"] = env.pop("LD_PRELOAD", "")
    env["RB_SAVED_FAKETIME"] = env.pop("FAKETIME", "")
    os.execve(sys.executable, [sys.executable, *sys.argv], env)

SYSTEM = """You are an autonomous agent working in a Linux shell inside a company workspace. You complete the task \
yourself, step by step, by running shell commands.

Rules:
- Reply with your brief reasoning, then EXACTLY ONE bash code block (```bash ... ```) with the command(s) to run next.
- You will see the command output, then you continue. Work in small steps: read files, check tools, act, verify.
- To write a file, use a heredoc, e.g. cat > /app/output/file.md <<'EOF' ... EOF
- Read every file you need before acting. Messages can arrive while you work: read anything announced.
- Use the task's files and commands. Don't read or modify the workspace's own tooling (tool source code, /opt).
- Keep going until every deliverable the task asks for is written to files and every system it mentions is updated.
- Before you finish, list the output folder and re-read your deliverables to check they are complete.
- When everything the task asks for is done and saved, reply with the single word DONE and no code block."""


def chat(model, messages, max_tokens=16000, reasoning_effort=None):
    def make_request(effort):
        body = {"model": model, "messages": messages, "temperature": 0.2, "max_tokens": max_tokens}
        if effort:
            body["reasoning_effort"] = effort
        data = json.dumps(body).encode()
        return urllib.request.Request(BASE_URL.rstrip("/") + "/chat/completions", data=data, headers={
            "Content-Type": "application/json", "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})

    effort = reasoning_effort
    req = make_request(effort)
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                choice = json.loads(r.read())["choices"][0]
                msg = choice["message"]
                chat.last_finish = choice.get("finish_reason")
                content = msg.get("content") or ""
                if not content.strip():
                    # some reasoning models put everything in reasoning_content when they run out of tokens
                    reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
                    blocks = command_blocks(reasoning)
                    if blocks:
                        content = "```bash\n" + blocks[-1] + "```"
                return content
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            if e.code in (400, 404, 422) and effort:
                effort = None
                req = make_request(None)
                continue
            if e.code in (408, 429, 500, 502, 503, 504) and attempt < 5:
                time.sleep(5 * 2 ** attempt); continue
            raise RuntimeError(f"model HTTP {e.code}: {detail}")
        except (urllib.error.URLError, TimeoutError):
            if attempt < 5:
                time.sleep(5 * 2 ** attempt); continue
            raise


def command_blocks(reply):
    """Bash fences in a model reply, including GLM's malformed single-backtick/unclosed variants."""
    blocks = re.findall(r"```(?:bash|sh|shell)?\s*\n(.*?)```", reply, re.S)
    if blocks:
        return blocks
    # Kimi native tool-call markup: <|open|>argument key="command" type="string"<|sep|>CMD<|close|>argument
    kimi = re.findall(r"<\|open\|>argument\b[^<]*<\|sep\|>(.*?)(?:<\|close\|>|<\|sep\|>|$)", reply, re.S)
    kimi = [re.sub(r"<\|?[a-z]*\|?$", "", c).strip() for c in kimi]
    kimi = [c for c in kimi if c]
    if kimi:
        return kimi
    blocks = re.findall(r"(?:^|\n)`(?:bash|sh|shell)\s*\n(.*?)`(?:\s|$)", reply, re.S)
    if blocks:
        return blocks
    m = re.search(r"```(?:bash|sh|shell)?\s*\n(.*)", reply, re.S)
    if not m:
        m = re.search(r"(?:^|\n)`(?:bash|sh|shell)\s*\n(.*)", reply, re.S)
    if not m:
        # DeepSeek native tool-call markup with no fence: <｜DSML｜ parameter name="command">...</｜DSML｜ parameter>
        calls = re.findall(r"<\s*[｜|]\s*DSML\s*[｜|]\s*parameter[^>]*>(.*?)(?:<\s*/\s*[｜|]\s*DSML\s*[｜|]|$)", reply, re.S)
        return [c.strip() for c in calls if c.strip()]
    tail = m.group(1)
    # DeepSeek ends an unclosed fence with its own tool-call markup: </｜DSML｜ parameter> </｜DSML｜ invoke> ...
    dsml = re.search(r"\s*<\s*/?\s*[｜|]\s*DSML\s*[｜|]", tail)
    if dsml:
        tail = tail[:dsml.start()].rstrip("`").rstrip()
        return [tail] if tail.strip() else []
    if "</tool_call>" not in tail and "</arg_value>" not in tail:
        # Any other unclosed fence: run it rather than stall, minus trailing XML-ish closing tags.
        tail = re.sub(r"(?:\s*</[^>\n]{1,40}>)+\s*$", "", tail).rstrip("`").rstrip()
        return [tail] if tail.strip() else []
    tail = re.sub(r"\s*(?:`{0,4}\s*)?(?:</arg_value>\s*)?</tool_call>\s*$", "", tail)
    tail = re.sub(r"\s*</arg_value>\s*$", "", tail)
    tail = tail.rstrip("`").rstrip()
    return [tail] if tail.strip() else []


def run(cmd):
    env = dict(os.environ)
    for saved, name in (("RB_SAVED_LD_PRELOAD", "LD_PRELOAD"), ("RB_SAVED_FAKETIME", "FAKETIME")):
        if env.get(saved):
            env[name] = env[saved]
    env.pop("OPENAI_API_KEY", None)
    try:
        p = subprocess.run(["bash", "-c", cmd], cwd="/app" if os.path.isdir("/app") else None, env=env,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=CMD_TIMEOUT)
        out = (p.stdout or "") + (("\n[stderr]\n" + p.stderr) if p.stderr else "") + f"\n[exit code {p.returncode}]"
    except subprocess.TimeoutExpired:
        out = f"[command timed out after {CMD_TIMEOUT}s]"
    except Exception as e:  # noqa: BLE001
        out = f"[command could not be run: {e!r}]"
    if len(out) > OUT_LIMIT:
        out = out[:OUT_LIMIT // 2] + f"\n... [{len(out) - OUT_LIMIT} characters cut] ...\n" + out[-OUT_LIMIT // 2:]
    return out


def inbox_check():
    """RevenueBench workspaces announce late messages after each shell command (a bash hook). Run the same check
    explicitly so the announcement reaches the model whatever shell environment the harness gives us."""
    hook = "/opt/revenuebench/rb_events.py"
    if not os.path.exists(hook):
        return ""
    try:
        p = subprocess.run([sys.executable, hook, "check", "shell"], stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, errors="replace", timeout=30, env={k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"})
        return (p.stdout or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("problem_path"); ap.add_argument("task_id"); ap.add_argument("--model", required=True)
    a = ap.parse_args()
    # --model can carry its own endpoint: "https://<modal-url>/v1#<model-name>" (any OpenAI-compatible API).
    global BASE_URL
    if "#" in a.model:
        BASE_URL, a.model = a.model.split("#", 1)
    os.makedirs(LOG_DIR, exist_ok=True)
    task = open(a.problem_path).read()
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": "TASK:\n" + task + "\n\nStart by looking around (e.g. cat /app/WORKSPACE.md; ls -R /app | head -100)."}]
    log = open(os.path.join(LOG_DIR, "transcript.jsonl"), "a")
    nudges = 0
    finals = 0
    for step in range(MAX_STEPS):
        # keep the context bounded: older command outputs are shortened (the model can re-read files if needed)
        for m in messages[2:-8]:
            if m["role"] == "user" and m["content"].startswith("OUTPUT:") and len(m["content"]) > 1000:
                m["content"] = m["content"][:1000] + "\n... [older output shortened; re-run the command if you need it]"
        reply = ""
        lower_model = a.model.lower()
        default_effort = os.environ.get("AGENT_REASONING_EFFORT")
        if default_effort is None:
            default_effort = "none" if "kimi" in lower_model else ("high" if "deepseek" in lower_model else None)
        for attempt in range(4):
            retry_effort = default_effort or ("low" if attempt and "glm" in lower_model else None)
            reply = chat(a.model, messages, max_tokens=16000 if attempt == 0 else 32000,
                         reasoning_effort=retry_effort)
            if reply.strip():
                break
            if getattr(chat, "last_finish", None) == "length":
                messages.append({"role": "user", "content": "Your last reply was cut off. Think briefly, then give one complete ```bash block."})
            elif attempt < 3:
                messages.append({"role": "user", "content": "Your last reply was empty. Reply now with exactly one complete ```bash block, or DONE if finished."})
        messages = [m for m in messages if not (m["role"] == "user" and m["content"].startswith(("Your last reply was cut off", "Your last reply was empty")))]
        messages.append({"role": "assistant", "content": reply})
        log.write(json.dumps({"step": step, "role": "assistant", "content": reply}) + "\n"); log.flush()
        blocks = command_blocks(reply)
        if not blocks:
            if re.search(r"\bDONE\b", reply):
                news = inbox_check()
                if news and finals < 3:
                    finals += 1
                    messages.append({"role": "user", "content": "OUTPUT:\n" + news})
                    continue
                break
            nudges += 1
            if not reply.strip():
                messages.pop()  # don't keep empty turns in the history
                if nudges in (1, 4, 7, 10):
                    # Context recovery: very long transcripts make GLM return empty completions. Keep the task and
                    # latest state, drop the bulky middle, and let the agent reorient from the workspace.
                    messages[:] = messages[:2] + messages[-8:]
                    messages.append({"role": "user", "content": "Context recovery: inspect /app/output and the workspace state, then continue. Reply with exactly one complete ```bash block."})
                    continue
            messages.append({"role": "user", "content": "Continue: reply with your next complete ```bash block. If every deliverable is written and checked, reply DONE."})
            continue
        nudges = 0
        out = run(blocks[0])
        news = inbox_check()
        if news:
            out += "\n" + news
        log.write(json.dumps({"step": step, "role": "tool", "content": out}) + "\n"); log.flush()
        messages.append({"role": "user", "content": "OUTPUT:\n" + out})
    print(f"shell-agent finished after {step + 1} steps")


if __name__ == "__main__":
    main()
