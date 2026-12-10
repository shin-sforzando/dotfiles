# dotfiles

<!-- Badges -->

[![Last Commit](https://img.shields.io/github/last-commit/shin-sforzando/dotfiles)](https://github.com/shin-sforzando/dotfiles/graphs/commit-activity)
[![Commitizen friendly](https://img.shields.io/badge/commitizen-friendly-brightgreen.svg)](http://commitizen.github.io/cz-cli/)
[![managed with chezmoi](https://img.shields.io/badge/managed%20with-chezmoi-blue)](https://www.chezmoi.io/)
[![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux-lightgrey)](https://github.com/shin-sforzando/dotfiles)

<!-- Synopsis -->

My dotfiles managed by [chezmoi](https://www.chezmoi.io/) + [Sheldon](https://sheldon.cli.rs/).

<!-- TOC -->

- [Features](#features)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
  - [New Machine Setup](#new-machine-setup)
    - [Install Homebrew](#install-homebrew)
    - [Init with chezmoi](#init-with-chezmoi)
  - [Manual Steps](#manual-steps)
- [Daily Usage](#daily-usage)
  - [Update dotfiles](#update-dotfiles)
  - [Update Sheldon plugins](#update-sheldon-plugins)
  - [Add custom aliases](#add-custom-aliases)
  - [Edit Brewfile](#edit-brewfile)
  - [Pre-commit hooks](#pre-commit-hooks)
  - [Sync cmux workspaces](#sync-cmux-workspaces)
- [Key Components](#key-components)
  - [Managed Configurations](#managed-configurations)
  - [Sheldon Plugins](#sheldon-plugins)
  - [Starship Prompt](#starship-prompt)
  - [Neovim](#neovim)
- [Troubleshooting](#troubleshooting)
- [References](#references)
- [Misc](#misc)

## Features

- **Cross-platform**: macOS (Apple Silicon) and MX Linux
- **Fast**: Sheldon-based plugin management
- **Modern**: Starship prompt, lazy.nvim, and latest CLI tools
- **Automated**: One-command setup via Homebrew / Linuxbrew

## Prerequisites

Before starting, ensure you have:

- **Operating System**: macOS (Apple Silicon) or MX Linux
- **Shell**: Zsh (macOS default; install on Linux if needed)
- **Tools**: Git, curl
- **Network**: Internet connection for package installation
- **Permissions**: Sudo access for shell and package manager setup

## Quick Start

### New Machine Setup

> [!NOTE]
> Please perform the following steps in Zsh.
> macOS now defaults to Zsh, but Linux does not necessarily default to Zsh.

#### Install Homebrew

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

#### Init with chezmoi

```bash
sh -c "$(curl -fsLS get.chezmoi.io)" -- init --apply shin-sforzando
```

This will:

1. Install chezmoi
2. Clone this repository to `~/.local/share/chezmoi/`
3. Install Homebrew (macOS) or Linuxbrew (Linux)
4. Install all packages from Brewfile (macOS-only packages are skipped on Linux via `OS.mac?`)
5. Set up Rust, Node.js, and other tools
6. Apply all dotfiles to your home directory

### Manual Steps

After automated setup, complete these manual steps:

```bash
# 1. Set default shell
# macOS:
sudo chsh -s $(brew --prefix)/bin/zsh
# Linux:
chsh -s $(which zsh)

# 2. Set up GPG key
gpg --keyserver hkps://keys.openpgp.org --search-keys shin@sforzando.co.jp
gpg --edit-key KEYID
> trust

# 3. Log in to Atuin for shell history sync
atuin login --key "$(op read "op://Personal/Atuin Key/key")"
atuin sync

# 4. Set up Tailscale SSH
# macOS: if a GUI Tailscale.app was installed, uninstall it first (and remove
#        its System Extension) so OSS tailscaled (from Brewfile) owns the TUN.
#        The macOS services script auto-runs `brew services start tailscale`.
# Advertise Tailscale SSH (browser auth; re-mention existing non-default flags):
sudo tailscale up --ssh
# Tip: set the SSH rule (autogroup:member -> autogroup:self) to action:accept
#      in the admin console to skip the periodic check-mode re-auth.
# Pitfalls: see TROUBLESHOOTING.md "Tailscale / SSH".

# 5. Enable git hooks (Lefthook) in the chezmoi source repo
# The lefthook binary is installed via Brewfile, but hooks must be activated once per clone.
cd ~/.local/share/chezmoi
lefthook install

# 6. (macOS, optional) Ambient Context -> Obsidian daily notes (ambient-daily)
# Only for Macs that run Ambient Context (the Mac Studio, not the MacBook Air).
# chezmoi deploys ambient-daily, its LaunchAgent and the Claude Desktop MCP entry
# only where /Applications/Ambient Context.app exists, and removes them where it
# does not; everything below lives in app settings or macOS privacy grants.
# a. Install Ambient Context from its signed DMG (it has no Homebrew cask):
#    https://github.com/dragthelake/ambient-context/releases
#    Grant Accessibility when asked and keep the default folder ~/Documents/Ambient Context.
#    Then deploy the parts that waited for the app:
chezmoi apply
# b. Agent tab: connect Claude Code (model claude-sonnet-5, effort medium) and
#    leave the daily schedule empty; ambient-daily asks for the KB at 06:00 itself.
# c. Agent tab prompt editor: replace ingest-apps, ingest-messages and
#    ingest-websites with the file of the same name in assets/ambient-context/
#    (editing through the app
#    validates the prompt and records it in the Ledger, which copying the file
#    would skip). Leave every other prompt at the bundled default.
# d. Run it once, then allow AmbientDaily to access the Documents folder and
#    iCloud Drive in the dialogs that follow.
#    It writes day, week and month notes into Daily/<YYYY-MM>/ and their charts in
#    _assets/ambient-daily/ (see TROUBLESHOOTING.md for the categories file).
launchctl kickstart "gui/$(id -u)/jp.co.sforzando.ambient-daily"

# 7. (macOS, optional) AgentDeck on the Ulanzi D200X deck
# Only for Macs with Ulanzi Studio (the Mac Studio, not the MacBook Air).
# chezmoi installs the AgentDeck daemon only where /Applications/Ulanzi Studio.app
# exists. Its Claude Code hooks ship to every Mac and fail fast without a daemon.
# a. Install Ulanzi Studio by hand (it has no Homebrew cask), then deploy the daemon:
chezmoi apply
# b. Ulanzi Studio Marketplace: install the AgentDeck plugin, then drop the
#    AgentDeck action on every key it may use (a dedicated page works best).
#    Plugins live in ~/Library/Application Support/Ulanzi/UlanziDeck/Plugins/.
# c. Start a new Claude Code session; each session gets its own key.

# 8. (macOS) Orca settings
# Orca keeps its settings in a SQLite profile DB alongside session and tab state,
# so chezmoi cannot sync them; set them by hand in Orca Settings on every Mac.
# chezmoi already ships the cask, the font (Brewfile) and Orca's agent status
# hooks in ~/.claude/settings.json.
# a. Launch Orca, finish onboarding and sign in (Bots and GitHub need the account).
# b. Match the Mac Studio (setting key in parentheses):
#    - Language: Japanese (uiLanguage)
#    - App font: NotoSansM NFM (appFontFamily)
#    - Terminal font: UDEV Gothic NF, 15 (terminalFontFamily, terminalFontSize)
#    - Terminal themes: Kanagawa dark, Builtin Tango Light light (terminalThemeDark/Light)
#    - Chat: match the terminal interface (nativeChatAppearance)
#    - Branch prefix: none (branchPrefix)
#    - Git & Source Control > Action recipes > Commit message > Command template:
#      keep {basePrompt} on the first line, add a blank line, then paste
#      assets/orca/commit-message-prompt.txt
#      (sourceControlAi.actions.commitMessage.commandInputTemplate). Dropping
#      {basePrompt} also drops Orca's built-in prompt and the diff context it carries.
#      Orca mirrors the text after {basePrompt} into the legacy commitMessageAi.customPrompt
#    Agent permissions stay at the default (full-access) until a policy is chosen.
# c. Add projects with Add Repo, but never create Orca workspaces for the chezmoi
#    source repo: apply deploys whatever its checkout holds, so work on main only.
# d. Verify the values (read-only; Orca may hold newer edits in memory until it writes):
sqlite3 -readonly "$HOME/Library/Application Support/orca/profiles/local-default/profile-state.db" \
  "select payload from profile_state_documents where domain='settings'" |
  jq '{uiLanguage, appFontFamily, terminalFontFamily, terminalFontSize, terminalThemeDark, terminalThemeLight, nativeChatAppearance, branchPrefix, commitTemplate: .sourceControlAi.actions.commitMessage.commandInputTemplate}'
```

> [!NOTE]
> The encryption key is stored in 1Password ("Atuin Key" item) and retrieved via the `op` CLI.
> On the first machine, save your key to 1Password with: `atuin key | op item create --category Password --title "Atuin Key" --field "key[concealed]=$(cat)"`

## Daily Usage

### Update dotfiles

> [!NOTE]
> Auto-commit and auto-push are enabled via chezmoi's `git.autoCommit` and `git.autoPush` settings.
> Changes made via `chezmoi add`, `chezmoi edit`, or `chezmoi apply` are automatically committed and pushed to the remote repository.
> This ensures your dotfiles are always backed up and synchronized across machines.

```bash
# Edit a file
chezmoi edit ~/.zshrc

# Preview changes
chezmoi diff

# Apply changes
chezmoi apply
```

### Update Sheldon plugins

> [!NOTE]
> Sheldon plugins are automatically updated when `plugins.toml` changes via `run_onchange` script.

### Add custom aliases

Custom aliases are organized in separate files for maintainability:

```bash
# Edit or create a new alias file
chezmoi edit ~/.config/zsh/aliases/brew.zsh

# Apply changes
chezmoi apply
```

All `*.zsh` files in `~/.config/zsh/aliases/` are automatically loaded by `.zshrc`.

### Edit Brewfile

> [!IMPORTANT]
> `Brewfile` is NOT copied to `~/` to avoid accidental edits.
> It only exists in the chezmoi source directory.

Brewfile is a Ruby DSL. Platform-specific packages are guarded by `OS.mac?` / `OS.linux?`:

- **Common**: CLI tools shared across macOS and Linux (e.g. `bat`, `fzf`, `ripgrep`)
- **`if OS.mac?`**: macOS-only formulae (`m-cli`, `mas`, `terminal-notifier`), casks, and App Store apps
- **`if OS.linux?`**: Linux-only formulae (`libnotify`)

```bash
# Edit Brewfile
cd ~/.local/share/chezmoi
vim Brewfile

# Install/update packages
brew bundle --file=~/.local/share/chezmoi/Brewfile
```

### Pre-commit hooks

> [!NOTE]
> This repo uses [Lefthook](https://lefthook.dev/) (`lefthook.yml`) to keep commits clean.
> Activate the hooks once per clone with `lefthook install` (see [Manual Steps](#manual-steps)).

On each commit, the `pre-commit` hook:

- Sorts the Claude permission allowlist in `.claude/settings.local.json` (`jq`)
- Formats shell scripts with `shfmt`
- Lints Markdown (`markdownlint-cli2`) and validates JSON (`jq`)

### Sync cmux workspaces

`cmux-sync` carries the cmux sidebar (workspace order, titles, colors, cwd, groups, pins and
the selected workspace) between Macs through iCloud Drive. Push on the Mac you leave, pull on
the Mac you move to. The same two commands are in cmux's Command Palette as
**Workspace Sync: Push** and **Workspace Sync: Pull**; both run in a new terminal tab.

```bash
cmux-sync push               # save this Mac's layout to iCloud Drive
cmux-sync show               # print the saved layout without touching cmux
cmux-sync pull --dry-run     # preview where each workspace opens and which repos get cloned
cmux-sync pull               # ask y/N, then rebuild every workspace in this window
cmux-sync pull --from ~/.local/state/cmux-sync/before-pull.json   # undo the last pull
```

> [!WARNING]
> `pull` closes every workspace in the window, including running shells and Claude Code
> sessions, after the new ones are created. Layout comes back with `--from`; processes do not.

- Repositories missing on the receiving Mac are cloned with `ghq get` into `~/Workspace`.
  A clone that needs credentials git does not have (a private repo never cloned on that Mac)
  fails instead of prompting, opens at the nearest existing parent, and is listed in the log.
- The result of a pull goes to a cmux notification and `~/.local/state/cmux-sync/last-pull.log`,
  because the tab that ran it closes with its workspace.
- After editing the script, run `/usr/bin/python3 -m unittest tests/test_cmux_sync.py` from this
  repo. Problems are covered in [Troubleshooting](./TROUBLESHOOTING.md#cmux-workspace-同期).

## Key Components

### Managed Configurations

This repository manages configurations for the following applications:

| Tool         | Description                             | Config Path                                |
| ------------ | --------------------------------------- | ------------------------------------------ |
| **Ghostty**  | GPU-accelerated terminal emulator       | `~/.config/ghostty/`                       |
| **Helix**    | Post-modern modal text editor           | `~/.config/helix/`                         |
| **Neovim**   | Vim-fork with lazy.nvim plugin manager  | `~/.config/nvim/`                          |
| **Zed**      | High-performance, AI-native code editor | `~/.config/zed/`                           |
| **Zellij**   | Terminal workspace and multiplexer      | `~/.config/zellij/`                        |
| **Yazi**     | Blazing fast terminal file manager      | `~/.config/yazi/` (auto-installs packages) |
| **direnv**   | Per-directory environment variables     | `~/.config/direnv/`                        |
| **ov**       | Feature-rich terminal pager             | `~/.config/ov/`                            |
| **Starship** | Cross-shell prompt                      | `~/.config/starship.toml`                  |
| **Sheldon**  | Fast Zsh plugin manager                 | `~/.config/sheldon/`                       |
| **topgrade** | System update manager                   | `~/.config/topgrade.toml`                  |
| **Atuin**    | Shell history sync (E2E encrypted)      | `~/.config/atuin/`                         |
| **SSH**      | Tailscale SSH host aliases (keyless)    | `~/.ssh/config`                            |
| **ambient-daily** | Writes Obsidian daily notes from Ambient Context's KB (Macs with Ambient Context) | `~/.local/bin/ambient-daily`, `~/.config/ambient-daily/`, `~/Library/LaunchAgents/` |
| **Claude Desktop MCP** | Merges the `ambient-context` MCP server into Desktop's config (Macs with Ambient Context) | `~/Library/Application Support/Claude/claude_desktop_config.json` (`mcpServers` only) |
| **cmux-sync** | Carries the cmux workspace layout between Macs via iCloud Drive | `~/.local/bin/cmux-sync`, `~/.config/cmux/cmux.json` (Command Palette actions) |
| **AgentDeck** | Shows Claude Code sessions on the Ulanzi D200X (daemon on Macs with Ulanzi Studio) | `~/.claude/settings.json` (hooks), `~/Library/LaunchAgents/dev.agentdeck.daemon.plist`, `~/.agentdeck/` |

> [!NOTE]
> ambient-daily runs through a generated `~/Applications/AmbientDaily.app` so it can hold
> its own privacy grants. After editing the script or its prompt, run
> `/usr/bin/python3 -m unittest discover -s tests -p test_ambient_daily.py` from this repo;
> problems are covered in [Troubleshooting](./TROUBLESHOOTING.md#ambient-context--obsidian連携).
>
> Claude Desktop rewrites its config while running and keeps an API key in it, so only the
> `mcpServers` entries are merged in with jq. Restart Claude Desktop after `chezmoi apply`.
>
> Yazi plugins are automatically installed/updated via `run_onchange` script when `package.toml` changes.
>
> SSH uses [Tailscale SSH](https://tailscale.com/kb/1193/tailscale-ssh) (keyless, by
> Tailscale node identity). `HostName` entries use Tailscale IPs (100.x) instead of
> MagicDNS names — see [Troubleshooting](./TROUBLESHOOTING.md#tailscale--ssh) for why.

### Sheldon Plugins

Only 5 essential plugins for fast startup:

- `zsh-autosuggestions` - Fish-like autosuggestions
- `zsh-completions` - Additional completion definitions
- `zsh-history-substring-search` - History search (up/down arrows)
- `zsh-you-should-use` - Reminds you to use existing aliases
- `zsh-syntax-highlighting` - Fish-like syntax highlighting

### Starship Prompt

Fast, customizable prompt with Git status, language versions, and more.

To customize: `chezmoi edit ~/.config/starship.toml`

### Neovim

Minimal configuration using lazy.nvim:

- Basic editor settings (line numbers, indentation, etc.)
- Clipboard integration
- Kanagawa color scheme
- Telescope fuzzy finder (`<leader>ff` for files, `<leader>fg` for grep)
- Treesitter for better syntax highlighting and indentation
- Claude Code integration (`<leader>ac` to toggle, `<leader>as` to send selection)
- Easy to extend with additional plugins

## Troubleshooting

For comprehensive troubleshooting, see **[TROUBLESHOOTING.md](./TROUBLESHOOTING.md)**.

**Quick fixes:**

- **Shell doesn't recognize commands**: `source ~/.zshrc` or restart terminal
- **Plugins not loading**: `sheldon lock --update` and `exec zsh`
- **chezmoi not applying changes**: `chezmoi diff` then `chezmoi apply --force`
- **PATH not working**: Check `~/.zprofile` exists and run `exec zsh`
- **GPG/SSH issues**: `gpgconf --kill gpg-agent` then `exec zsh`

**Common issues:**

- [Initial setup problems](./TROUBLESHOOTING.md#初期セットアップ)
- [Shell and prompt issues](./TROUBLESHOOTING.md#シェルプロンプト)
- [chezmoi-specific problems](./TROUBLESHOOTING.md#chezmoi)
- [GPG/SSH/YubiKey setup](./TROUBLESHOOTING.md#gpgsshyubikey)

## References

- [chezmoi](https://www.chezmoi.io) - Manage your dotfiles across multiple machines
- [Sheldon](https://sheldon.cli.rs) - Fast, configurable shell plugin manager
- [Starship](https://starship.rs) - Cross-shell prompt
- [Ghostty](https://ghostty.org) - GPU-accelerated terminal emulator
- [Helix](https://helix-editor.com) - Post-modern modal text editor
- [Neovim](https://neovim.io) - Hyperextensible Vim-based text editor
- [lazy.nvim](https://lazy.folke.io) - Modern plugin manager for Neovim
- [Zed](https://zed.dev) - High-performance, multiplayer code editor
- [Zellij](https://zellij.dev) - Terminal workspace and multiplexer
- [Yazi](https://yazi-rs.github.io) - Blazing fast terminal file manager
- [direnv](https://direnv.net) - Unclutter your .profile
- [ov](https://noborus.github.io/ov/) - Feature-rich terminal pager
- [topgrade](https://github.com/topgrade-rs/topgrade) - Upgrade all the things
- [Atuin](https://atuin.sh) - Magical shell history sync
- [Lefthook](https://lefthook.dev) - Fast and powerful Git hooks manager

## Misc

This repository is [Commitizen](https://commitizen.github.io/cz-cli/) friendly, following [GitHub flow](https://docs.github.com/en/get-started/quickstart/github-flow).
