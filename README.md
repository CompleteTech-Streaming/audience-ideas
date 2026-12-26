# Audience ideas, built live by a swarm of AI sessions

This is the workshop of the **CompleteTech** Christmas stream. Viewers suggest ideas in the chat, and AI coding sessions build them live as small terminal programs.

## How the show works

1. **An idea is picked.** The host chooses one from the chat and writes it down as a task.
2. **The swarm gets to work.** Usually three sessions build the same idea, one each from Claude Code, Codex and Antigravity, so you can compare them. A bigger idea is split into parts, one session per part.
3. **The work is checked.** Its tests run twice in the session's virtual machine. A scan looks for keys, personal details, and network or shell calls.
4. **It merges by itself.** Everything in `ideas/` was written by AI sessions on the stream. No person reviewed the code first, so read it before you run it.

## Try one

You need Python 3.12 or newer and a terminal of at least 60 by 24 characters. There is nothing to install.

    python3 ideas/<idea>/<team>/main.py          the full thing, Ctrl+C ends it
    python3 ideas/<idea>/<team>/main.py --once   one picture

## Taking part

Suggest an idea in the stream chat. Pull requests from outside aren't merged automatically.

## License

MIT
