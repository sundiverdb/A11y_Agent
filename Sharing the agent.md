# Sharing the agent

**English** | [Français](Sharing%20the%20agent.fr.md)

One Mac runs the agent, and people you trust open it in their browser over Tailscale. They install only Tailscale.
Do every step on the Mac that will run the agent. It must stay on, awake and signed in.

## 1. Install the agent

If the agent isn't on this Mac yet, follow steps 1 to 3 of [Getting started for Mac](Getting%20started%20for%20Mac.md).
Then open Terminal and go to the agent's folder. Change the path if yours is somewhere else:

```
cd ~/Developer/Github/A11y_Agent
```

Get the latest version:

```
git switch main && git pull
```

Run the setup. When the page opens in your browser, close the Terminal window that says the server is listening:

```
open "Start A11y Agent.command"
```

## 2. List the people

```
open -e a11y_agent.env
```

Add this line with everyone's **Tailscale login**, including yours. It's the account they sign in to Tailscale with,
which may differ from their work address:

```
A11Y_SHARED_USERS=you@example.com,colleague@example.com
```

WAVE uses your paid credits, so it's off for everyone. To allow it for some people, add their logins:

```
A11Y_SHARED_WAVE_USERS=you@example.com
```

For RGAA audits, add the `ASQATASUN_` lines too (see `.env.example`). If Asqatasun runs on this same Mac, use
`ASQATASUN_URL=http://127.0.0.1:8080`. Save the file. Later changes to the list of people work at once, with no restart.

## 3. Start it, now and at every login

```
.venv/bin/python shared_service.py install
```

It should say **The shared agent is running.**

## 4. Turn on the https address

```
/Applications/Tailscale.app/Contents/MacOS/Tailscale serve --bg 5001
```

The first time, Tailscale shows a link where you turn on HTTPS certificates. Open it, approve, and run the command again
if it asks. It then prints your address, such as `https://your-mac.tail1234.ts.net`. The certificate is free and renews by itself.

Certificates are listed publicly, so this Mac's Tailscale name becomes public. The agent does not.

## 5. Invite people

On the [Tailscale machines page](https://login.tailscale.com/admin/machines), share this Mac with each person, then send
them the https address. If the page says someone isn't on the list, it shows the login to add in step 2.

## Later

Update to the latest version:

```
git pull && .venv/bin/python setup_agent.py && .venv/bin/python shared_service.py restart
```

Check whether it's running:

```
.venv/bin/python shared_service.py status
```

Stop sharing:

```
.venv/bin/python shared_service.py uninstall
```
```
/Applications/Tailscale.app/Contents/MacOS/Tailscale serve reset
```

`serve reset` removes everything this Mac shares through Tailscale Serve, not only the agent.

## Good to know

- Everyone's results are kept on this Mac, in `~/.a11y_agent/shared/`. Other people can't open them from the page, but
  anyone who can use this Mac can read them.
- Private addresses, such as devices on your home network, are refused. RGAA is the exception to watch: Asqatasun loads
  pages itself, so a public page that redirects to a private address isn't stopped. Share only with people you trust.
- While the shared agent is running, `Start A11y Agent.command` can't open a separate copy on this Mac. Use the https address.
- Messages and errors are in `~/Library/Logs/A11yAgent.log`.
