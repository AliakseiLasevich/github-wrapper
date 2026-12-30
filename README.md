# ghw — multi-account GitHub wrapper for Linux

`ghw` wraps `git` + `gh` (GitHub CLI). Before a network/identity operation
(`pull`, `push`, `fetch`, `clone`, `commit`, `gh api`, `gh pr`, …) it asks
which account to use — you pick the one with access — and runs the command
with **that account's** token, SSH key and commit identity, without touching
global `git`/`gh` config.

## Interactive mode (no commands to memorize)

Just run `ghw` in a terminal:

```
ghw  •  2 account(s)  •  repo pin: vectorgram-ai
  ▸ Git: pull / push / fetch / clone / commit
    GitHub: PR / issue / repo / API
    Accounts…
    Settings…
    Quit
```

Arrow keys / digits / Enter. Submenus cover git ops, GitHub ops, account
management (add/remove/SSH/switch) and settings (default account, repo pin,
doctor). All the CLI commands below still work for scripts.

## Install

```bash
./install.sh            # needs git + gh, installs to ~/.local/bin/ghw
```

Then log in each account once with `gh` (tokens are stored in the keyring):

```bash
gh auth login --user AliakseiLasevich   # SSH, default key
gh auth login --user vectorgram-ai      # SSH, separate key
```

`ghw` auto-discovers `gh auth` accounts on first use. To pin an SSH key /
host / commit identity per account:

```bash
ghw add <login>             # interactive: name + email
ghw add <login> --non-interactive
```

Config lives in `~/.config/ghw/accounts.yml`:

```yaml
accounts:
  - login: your-login
    name: Your Name
    email: you@example.com
    ssh_key: /home/ubu/.ssh/id_ed25519
    protocol: ssh
  - login: bot-login
    name: bot-login
    email: bot@example.com
    ssh_key: /home/ubu/.ssh/id_ed25519_vectorgram
    ssh_host: github.com-vg
    protocol: ssh
```

For a dedicated SSH host, add to `~/.ssh/config` (as in the example above):

```
Host github.com-vg
	HostName github.com
	User git
	IdentityFile ~/.ssh/id_ed25519_vectorgram
	IdentitiesOnly yes
```

## Usage

```bash
ghw pull                  # picker: choose account
ghw push origin main
ghw fetch --all
ghw commit -m "fix: ..."  # commits as the chosen account's name/email
ghw clone git@github.com:owner/repo.git
ghw api user
ghw pr create --fill
ghw issue list

ghw --as vectorgram-ai pull      # skip picker
ghw --no-ask pull                # pin / default / last-used account
ghw whoami
ghw list | ghw switch <login> | ghw remove <login>
ghw status | ghw doctor | ghw doctor --fix
ghw default <login>              # global default account
ghw pin <login>                  # pin account for this repo (.git/config ghw.account)
ghw unpin
ghw sync                         # fetch upstream + rebase current branch
ghw fork                         # gh repo fork with upstream remote
ghw completion bash | zsh
```

Local-only git commands (`status`, `log`, `diff`, `branch`, …) run plain
`git` without asking. Unknown commands fall back to `git`, then `gh`.

## SSH auto-setup

Before a network `git` op (`clone`, `pull`, `push`, `fetch`, `ls-remote`)
`ghw` checks that the account has an SSH key registered on GitHub:

1. **Reuse** an existing local key (`id_ed25519_<login>`, `id_ed25519`,
   `id_rsa`) if its public key is already on GitHub.
2. Otherwise **generate** `~/.ssh/id_ed25519_<login>` and try to register
   it via `gh api` (needs the `admin:public_key` token scope).
3. If that fails, it **shows the public key + the GitHub settings link**
   (`https://github.com/<login>/settings/keys/new`, opened in the browser),
   waits for you to press Enter / «продолжи», verifies the key via
   `gh api user/keys` or `ssh -T`, and only then runs your command.

Skip the check with `ghw --skip-ssh …`. Set up manually with
`ghw setup-ssh <login>`. Non-TTY runs stop with the key + link and ask you
to retry in a terminal.

## Account resolution order

`--as <login>` → repo pin (`ghw pin`) → global default (`ghw default`) →
last used (with `--no-ask`) → interactive picker. If a `pull`/`push` fails
with no access, ghw probes every account's token against the repo and offers
to retry with one that has access; if SSH fails it offers an HTTPS retry.

## How it works

- `gh` commands: run with `GH_TOKEN` of the chosen account.
- `git` network ops: `GIT_SSH_COMMAND=ssh -i <key> -o IdentitiesOnly=yes`,
  plus `-c user.name/-c user.email` and `-c url.<host>:.insteadOf=git@github.com:`
  overrides scoped to that one invocation. `clone`/`remote` URLs are rewritten
  to the account's SSH host.
