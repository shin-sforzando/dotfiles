# トラブルシューティング

このドキュメントは、dotfiles環境で発生する一般的な問題と解決方法をまとめたものです。

**目的別ガイド:**

- **初めてのセットアップ**: [初期セットアップ](#初期セットアップ)
- **Preztoからの移行**: [MIGRATION.md](./MIGRATION.md) の Stage 7
- **日常的な問題**: [シェル・プロンプト](#シェルプロンプト)、[chezmoi](#chezmoi)
- **環境診断**: [診断コマンド集](#診断コマンド集)

<!-- TOC -->

- [初期セットアップ](#初期セットアップ)
  - [Homebrewのインストールに失敗する](#homebrewのインストールに失敗する)
  - [chezmoi initが途中で止まる](#chezmoi-initが途中で止まる)
  - [run\_onceスクリプトが失敗した場合の再実行](#run_onceスクリプトが失敗した場合の再実行)
  - [デフォルトシェルの変更](#デフォルトシェルの変更)
- [シェル・プロンプト](#シェルプロンプト)
  - [コマンドが見つからない（PATH問題）](#コマンドが見つからないpath問題)
  - [Sheldonプラグインが読み込まれない](#sheldonプラグインが読み込まれない)
  - [Starshipプロンプトが表示されない](#starshipプロンプトが表示されない)
  - [コマンド履歴が保存されない](#コマンド履歴が保存されない)
  - [シェル補完が機能しない](#シェル補完が機能しない)
  - [シェル起動が遅い](#シェル起動が遅い)
- [chezmoi](#chezmoi)
  - [変更が適用されない](#変更が適用されない)
  - [ファイル競合エラー](#ファイル競合エラー)
  - [意図しない自動コミット・プッシュ](#意図しない自動コミットプッシュ)
  - [Brewfileの編集場所](#brewfileの編集場所)
- [GPG・SSH・YubiKey](#gpgsshyubikey)
  - [GPGキーの設定](#gpgキーの設定)
  - [SSH認証が機能しない](#ssh認証が機能しない)
  - [gpg-agentの再起動](#gpg-agentの再起動)
- [Tailscale / SSH](#tailscale--ssh)
  - [GUIアプリ削除後にSSHがタイムアウトする](#guiアプリ削除後にsshがタイムアウトする)
  - [MagicDNS名が解決しない（macOS）](#magicdns名が解決しないmacos)
  - [tailscale upが設定変更を拒否する](#tailscale-upが設定変更を拒否する)
  - [SSH接続のたびに再認証を求められる](#ssh接続のたびに再認証を求められる)
  - [SSH先でxterm-ghostty terminfoエラーが出る](#ssh先でxterm-ghostty-terminfoエラーが出る)
  - [QNAPでTailscale SSHが使えない](#qnapでtailscale-sshが使えない)
- [通知システム（Claude Code連携）](#通知システムclaude-code連携)
  - [通知が表示されない（macOS）](#通知が表示されないmacos)
  - [通知が表示されない（Linux）](#通知が表示されないlinux)
  - [statuslineが正しく表示されない](#statuslineが正しく表示されない)
- [Ambient Context / Obsidian連携](#ambient-context--obsidian連携)
  - [Daily Noteに書き込まれない](#daily-noteに書き込まれない)
  - [KBが欠けてノートが作られない](#kbが欠けてノートが作られない)
  - [「unbalanced ambient-context markers」で失敗する](#unbalanced-ambient-context-markersで失敗する)
  - [Markdownが崩れる・回帰テスト](#markdownが崩れる回帰テスト)
- [AgentDeck / Ulanzi D200X](#agentdeck--ulanzi-d200x)
  - [キーが OFFLINE のまま](#キーが-offline-のまま)
  - [デーモンの導入スクリプトが失敗する](#デーモンの導入スクリプトが失敗する)
  - [アンインストール](#アンインストール)
- [cmux Workspace 同期](#cmux-workspace-同期)
  - [リポジトリが clone されず親ディレクトリで開く](#リポジトリが-clone-されず親ディレクトリで開く)
  - [pull を取り消したい](#pull-を取り消したい)
  - [push が「nothing was pushed」で失敗する](#push-がnothing-was-pushedで失敗する)
  - [パレットのコマンドが Claude Code に入力される](#パレットのコマンドが-claude-code-に入力される)
- [ツール別の問題](#ツール別の問題)
  - [Homebrew / Linuxbrewの問題](#homebrew--linuxbrewの問題)
  - [topgradeの更新が失敗する](#topgradeの更新が失敗する)
  - [Zellijプラグインの問題](#zellijプラグインの問題)
  - [Neovimの問題](#neovimの問題)
  - [フォントが正しく表示されない](#フォントが正しく表示されない)
- [Linux固有の問題](#linux固有の問題)
  - [日本語入力（fcitx5）が機能しない](#日本語入力fcitx5が機能しない)
  - [Docker Desktopの権限問題](#docker-desktopの権限問題)
  - [SSH/VNCサービスの設定](#sshvncサービスの設定)
- [診断コマンド集](#診断コマンド集)
  - [環境確認](#環境確認)
  - [プロファイリング](#プロファイリング)
  - [chezmoi状態確認](#chezmoi状態確認)
  - [ログ確認](#ログ確認)

## 初期セットアップ

### Homebrewのインストールに失敗する

**症状**: Homebrew/Linuxbrewのインストールスクリプトがエラーで終了する

**原因と解決方法:**

**macOS:**

```bash
# Xcode Command Line Toolsがインストールされているか確認
xcode-select -p

# インストールされていない場合
xcode-select --install

# ネットワーク問題の場合は、一時的にVPNを切断
# 再度Homebrewインストールを実行
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

**Linux:**

```bash
# 依存パッケージのインストール
sudo apt update
sudo apt install build-essential procps curl file git

# 再度Linuxbrewインストールを実行
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### chezmoi initが途中で止まる

**症状**: `chezmoi init --apply` が途中でフリーズまたはエラーで停止する

**原因**: `run_once` スクリプトの実行時にネットワークエラーやパッケージインストール失敗が発生

**解決方法:**

```bash
# 1. chezmoiの状態を確認
chezmoi status

# 2. 詳細ログを有効にして再試行
chezmoi apply -v

# 3. 失敗したrun_onceスクリプトの状態をリセット（後述）
```

### run_onceスクリプトが失敗した場合の再実行

**症状**: `run_once_*.sh` スクリプトが失敗したが、chezmoiは「既に実行済み」として再実行しない

**原因**: chezmoiはスクリプトの実行状態を `~/.local/share/chezmoi/.state.boltdb` に記録している

**解決方法:**

```bash
# 特定のスクリプトの実行状態をリセット
chezmoi state delete-bucket --bucket=scriptState

# 再度適用
chezmoi apply -v

# または、特定のスクリプトのみ手動実行
bash ~/.local/share/chezmoi/.chezmoiscripts/run_once_before_install-packages.sh.tmpl
```

> [!WARNING]
> `delete-bucket` は **すべての** run_once スクリプトの状態をリセットします。
> 必要に応じて、スクリプトを手動で再実行してください。

### デフォルトシェルの変更

**症状**: Zshがインストールされているが、ログインシェルがBashのまま

**解決方法:**

**macOS:**

```bash
# Homebrew版Zshのパスを確認
brew --prefix zsh

# デフォルトシェルを変更
sudo chsh -s $(brew --prefix)/bin/zsh

# ログアウトして再ログイン
```

**Linux:**

```bash
# Zshのパスを確認
which zsh

# デフォルトシェルを変更
chsh -s $(which zsh)

# ログアウトして再ログイン
```

> [!NOTE]
> シェル変更後は、**必ずログアウト**してから新しいターミナルを開いてください。

## シェル・プロンプト

### コマンドが見つからない（PATH問題）

**症状**: `brew: command not found`、`starship: command not found` など

**原因**: `~/.zprofile` が読み込まれていない、またはHomebrew初期化が実行されていない

**診断:**

```bash
# PATHを確認
echo $PATH

# .zprofileが存在するか確認
ls -la ~/.zprofile

# Homebrewが初期化されているか確認（macOS）
which brew
```

**解決方法:**

```bash
# .zprofileが存在しない場合
chezmoi apply ~/.zprofile

# 手動でHomebrew初期化（一時的）
# macOS (Apple Silicon):
eval "$(/opt/homebrew/bin/brew shellenv)"

# macOS (Intel):
eval "$(/usr/local/bin/brew shellenv)"

# Linux:
eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"

# 新しいシェルで確認
exec zsh
```

### 非対話シェルだけツールのバージョンが違う（mise が効かない）

**症状**: 対話シェルでは mise が固定したバージョンが使われるのに、スクリプト・Git フック・エディタのタスク・
GUI から起動したアプリでは別のバージョン（多くは Homebrew 版）が使われる。
例: `zsh -lic 'node --version'` は v24.19.0 なのに `zsh -lc 'node --version'` は v26.7.0。

**原因**: zsh の起動ファイルの読み込み範囲が Homebrew と mise で非対称だったこと。

| 設定 | 記述場所 | 到達するシェル |
| --- | --- | --- |
| Homebrew | `~/.zprofile` の `path=(...)` と `brew shellenv`、加えて `/etc/paths.d/homebrew` | ほぼ全て |
| mise `activate` | `~/.zshrc` | 対話シェルのみ |

`mise activate zsh`（`--shims` なし）は zsh の `precmd` フックで PATH を書き換える方式なので、
`.zshrc` を読まないシェルでは一切効かず、Homebrew 側のバイナリがそのまま使われる。

**診断:**

```bash
# 3種のシェルで比較する。-lic だけ結果が違えば本件
for m in -c -lc -lic; do printf "%-4s " "$m"; zsh $m 'command -v node' ; done

# Homebrew 側に競合バイナリがあるか
which -a node
```

**解決方法:**

`~/.zprofile` が Homebrew 初期化の**後**に mise の shims を PATH へ載せる
（`chezmoi apply ~/.zprofile` で反映される）。shims は実行時にバージョンを解決する薄いラッパーなので、
フックが走らないシェルでも効く。対話シェルでは `.zshrc` の `mise activate` が実 install パスを
前に出すため、`command -v node` が shims を指さないのが正常。

```bash
# 一時的に手当てする場合
eval "$(mise activate zsh --shims)"
```

競合バイナリ自体を残さないため、node を推移的に引き込む Homebrew formula は使わない方針
（`markdownlint-cli2` は Brewfile から外し、mise の npm バックエンドへ移設済み）。
`brew uses --installed --recursive node` が空であることを保てば再発しない。

### Sheldonプラグインが読み込まれない

**症状**: シェル起動時にSheldonプラグイン（autosuggestions、syntax-highlightingなど）が機能しない

**診断:**

```bash
# Sheldonがインストールされているか
which sheldon

# プラグインロックファイルを確認
ls -la ~/.config/sheldon/plugins.lock

# Sheldonが正しく設定されているか
sheldon source
```

**解決方法:**

```bash
# プラグインを更新
sheldon lock --update

# .zshrcを再読み込み
source ~/.zshrc

# それでも解決しない場合、ロックファイルを削除して再生成
rm ~/.config/sheldon/plugins.lock
sheldon lock --update

# 新しいシェルで確認
exec zsh
```

### Starshipプロンプトが表示されない

**症状**: シェル起動後もStarshipプロンプトが表示されず、デフォルトプロンプトのまま

**診断:**

```bash
# Starshipがインストールされているか
which starship

# .zshrcでStarship初期化が記載されているか確認
grep "starship init" ~/.zshrc
```

**解決方法:**

```bash
# Starshipがインストールされていない場合
brew install starship

# .zshrcを再読み込み
source ~/.zshrc

# それでも表示されない場合、手動で初期化
eval "$(starship init zsh)"

# 新しいシェルで確認
exec zsh
```

### コマンド履歴が保存されない

**症状**: 新しいコマンドを入力しても、シェルを再起動すると履歴が消える

**原因**: `~/.zshrc` に履歴設定が含まれていない、または `HISTFILE` が正しく設定されていない

**診断:**

```bash
# HISTFILEの設定を確認
echo $HISTFILE

# .zsh_historyファイルが存在するか
ls -la ~/.zsh_history

# .zshrcの履歴設定を確認
grep "HISTFILE" ~/.zshrc
```

**解決方法:**

```bash
# chezmoiの最新版を取得して再適用
cd ~/.local/share/chezmoi
git pull
chezmoi apply

# 手動で履歴設定を確認（.zshrcに以下が含まれているべき）
# HISTFILE="${ZDOTDIR:-$HOME}/.zsh_history"
# HISTSIZE=10000
# SAVEHIST=10000
# setopt SHARE_HISTORY

# 新しいシェルで確認
exec zsh
```

### シェル補完が機能しない

**症状**: `git <Tab>` などで補完が効かない

**原因**: Sheldonプラグインが正しくロードされていない、または補完ファイルが生成されていない

**解決方法:**

```bash
# Sheldonプラグインを更新
sheldon lock --update

# 補完ディレクトリを確認
ls -la ~/.zsh_completions/

# compinit を再実行（手動）
autoload -Uz compinit && compinit

# 新しいシェルで確認
exec zsh
```

### シェル起動が遅い

**症状**: ターミナルを開くと、シェルの起動に3秒以上かかる

**原因**: プラグインの読み込み、補完の初期化、外部コマンドの実行などが影響

**診断:**

```bash
# .zshrcの先頭に以下を追加してプロファイリング
zmodload zsh/zprof

# .zshrcの末尾に以下を追加
zprof

# 新しいシェルを起動すると、処理時間が表示される
exec zsh
```

**解決方法:**

```bash
# プロファイリング結果を確認し、遅い処理を特定
# - compinit が遅い場合: キャッシュを有効化（.zshrcに既に含まれているはず）
# - Sheldon が遅い場合: プラグインを減らす
# - 外部コマンド（fastfetch等）が遅い場合: 実行条件を見直す

# プロファイリングを無効化するには、上記の追加行を削除
```

> [!NOTE]
> `.zshrc` の10-11行目にプロファイリング用のコメントアウト済みコードがあります。

## chezmoi

### 変更が適用されない

**症状**: `chezmoi edit` で変更したのに、実際のファイルに反映されない

**診断:**

```bash
# 変更内容を確認
chezmoi diff

# chezmoiの状態を確認
chezmoi status

# 管理されているファイル一覧
chezmoi managed
```

**解決方法:**

```bash
# 変更を適用
chezmoi apply

# 強制的に上書き
chezmoi apply --force

# 詳細ログを有効にして適用
chezmoi apply -v
```

### ファイル競合エラー

**症状**: `chezmoi apply` で「file has changed」と表示される

**原因**: chezmoiソースと実際のファイルが異なる（手動編集された可能性）

**解決方法:**

```bash
# 差分を確認
chezmoi diff <file>

# オプション1: chezmoiソースで上書き
chezmoi apply --force

# オプション2: 実際のファイルをchezmoiに取り込む
chezmoi add <file>

# オプション3: マージツールで解決
chezmoi merge <file>
```

### 意図しない自動コミット・プッシュ

**症状**: `chezmoi apply` のたびにGitコミット・プッシュが自動実行される

**原因**: `chezmoi.toml` で `git.autoCommit` と `git.autoPush` が有効になっている

**無効化する方法:**

```bash
# chezmoi設定ファイルを編集
chezmoi edit-config

# 以下のように変更（autoCommit/autoPushをfalseに）
[git]
    autoCommit = false
    autoPush = false
```

> [!NOTE]
> この設定を無効化すると、手動で `git add/commit/push` する必要があります。

### Brewfileの編集場所

**症状**: `~/Brewfile` を編集しても、`chezmoi diff` で変更が検出されない

**原因**: Brewfileは `~/.local/share/chezmoi/Brewfile` にのみ存在し、ホームディレクトリにはコピーされない設計

**正しい編集方法:**

```bash
# chezmoi経由で編集（推奨）
chezmoi cd
vim Brewfile

# または、直接編集
vim ~/.local/share/chezmoi/Brewfile

# パッケージをインストール
brew bundle --file=~/.local/share/chezmoi/Brewfile
```

## GPG・SSH・YubiKey

### GPGキーの設定

**症状**: シェル起動時に `gpgconf not found` エラーが表示される

**原因**: GPGがインストールされていない

**解決方法:**

```bash
# GPGのインストール確認
which gpg

# インストールされていない場合
brew install gnupg

# GPGキーのインポート
gpg --keyserver hkps://keys.openpgp.org --search-keys shin@sforzando.co.jp

# キーを信頼
gpg --edit-key KEYID
> trust
> 5 (I trust ultimately)
> quit
```

### SSH認証が機能しない

**症状**: GitHubへのSSH接続が失敗する、または `ssh-add -L` でキーが表示されない

**原因**: GPG AgentがSSH Agentとして機能していない

**診断:**

```bash
# SSH_AUTH_SOCK が設定されているか
echo $SSH_AUTH_SOCK

# gpg-agent が起動しているか
gpgconf --list-dirs agent-socket

# SSH鍵がロードされているか
ssh-add -L
```

**解決方法:**

```bash
# GPG Agentを再起動
gpgconf --kill gpg-agent
gpg-agent --daemon

# .zshrcを再読み込み
source ~/.zshrc

# SSH認証を確認
ssh -T git@github.com
```

### gpg-agentの再起動

**症状**: GPG Agentが応答しない、またはSSH認証が突然機能しなくなる

**解決方法:**

```bash
# GPG Agent を完全に停止
gpgconf --kill gpg-agent

# 再起動（.zshrcで自動起動される）
exec zsh

# 手動で起動する場合
gpg-agent --daemon --enable-ssh-support
```

## Tailscale / SSH

SSH接続はTailscale SSH（WireGuardのノードIDで認証、鍵レス）を主軸にしている。設定は
`~/.ssh/config`（`private_dot_ssh/private_config`）で管理し、`HostName` には MagicDNS名ではなく
Tailscale IP（100.x）を使う（理由は後述）。macOSは **オープンソース版 tailscaled（Homebrew formula）** を使う。

### GUIアプリ削除後にSSHがタイムアウトする

**症状**: macOSでGUI版TailscaleをアンインストールしOSS版に移行した後、`tailscale ping` は通るのに
`ssh <host>` が `Operation timed out` になる（outbound TCPだけ失敗）。

**原因**: 旧GUI版の **ネットワークSystem Extensionが残存**し、OSS版 tailscaled と二重稼働している。

**解決方法:**

```bash
# 残骸を確認
systemextensionsctl list | grep tailscale

# 残っていたら除去（再起動でorphan拡張が消えることが多い）。確実なのは再起動。
sudo reboot

# 再起動後もOSS版サービスを起動し直す
sudo brew services restart tailscale
sudo tailscale up --ssh
```

> 教訓: GUI版→OSS版へ移行する際は、.app を消す前に standalone 版アプリの正規アンインストールで
> System Extension も解除しておく。

### MagicDNS名が解決しない（macOS）

**症状**: `ssh host.taile7dbc.ts.net` が `Could not resolve hostname` になる。`nslookup host... 100.100.100.100`
では正しく解決する。

**原因**: OSS版 tailscaled on macOS は `/etc/resolver` に **search domain しか登録せず**、MagicDNS
リゾルバ（100.100.100.100）への振り分けを張らないことがある。

**解決方法**: ssh config の `HostName` を **Tailscale IP（100.x）** にする（このリポジトリはこの方式）。

```bash
# 各ホストのTailscale IPを確認
tailscale ip <host>
tailscale status
```

### tailscale upが設定変更を拒否する

**症状**: `tailscale up --ssh` 実行時に `requires mentioning all non-default flags` エラー。

**原因**: `tailscale up` は既存の非デフォルト設定をすべて再明示しないと上書きを拒否する。

**解決方法:**

```bash
# 既存の非デフォルトフラグを確認
tailscale debug prefs

# 既存フラグ（例: --accept-routes）を併記して実行
sudo tailscale up --ssh --accept-routes
# または現行設定をリセット（他の非デフォルト設定も消える点に注意）
sudo tailscale up --ssh --reset
```

### SSH接続のたびに再認証を求められる

**症状**: 自分の端末同士のSSHでも、約12時間ごとにブラウザでの再認証を求められる。

**原因**: Tailscaleのデフォルトの SSH ACL は **check モード**（定期的な再認証）。

**解決方法**: 管理コンソール → Access controls の SSHルール（`src: autogroup:member` → `dst: autogroup:self`）の
**Check mode を Off**（`action: check` → `accept`）にする。反映確認:

```bash
tailscale debug netmap | grep -i holdAndDelegate   # 消えていればaccept
```

### SSH先でxterm-ghostty terminfoエラーが出る

**症状**: SSH接続時に `tput: unknown terminal "xterm-ghostty"` が複数行出る、入力が不安定。

**原因**: GhosttyはSSH先へ `TERM=xterm-ghostty` を送るが、リモートにその terminfo が無い。

**解決方法**: Ghostty設定（`~/.config/ghostty/config`）で公式のSSH統合機能を有効化する。

```ini
# shell-integration = none のままでOK（GHOSTTY_SHELL_FEATURES経由で効く）
shell-integration-features = cursor,no-sudo,title,ssh-env,ssh-terminfo,path
```

- SSH時に `xterm-ghostty` terminfo を自動導入し、`tic` の無いホストでは `xterm-256color` にフォールバック。
- 反映には Ghostty の設定リロード（⌘⇧,）＋新規ウィンドウ、または再起動が必要
  （`echo $GHOSTTY_SHELL_FEATURES` に `ssh-env`・`ssh-terminfo` が出れば有効）。

### QNAPでTailscale SSHが使えない

**症状**: QNAP上で `tailscale up --ssh` が `The Tailscale SSH server does not run on QNAP.` で失敗。

**原因**: QNAPのTailscaleパッケージは Tailscale SSH サーバ機能を含まない。

**解決方法**: QNAPは **Tailscale経由＋標準sshd**（パスワードまたはSSH鍵）で接続する。ssh config の
`HostName` は Tailscale IP のまま、認証だけ従来方式にする。

## 通知システム（Claude Code連携）

### 通知が表示されない（macOS）

**症状**: Claude Codeのフックが実行されても、macOSの通知が表示されない

**原因**: `terminal-notifier` がインストールされていない、または `jq` が不足

**診断:**

```bash
# terminal-notifier のインストール確認
which terminal-notifier

# jq のインストール確認
which jq
```

**解決方法:**

```bash
# 不足しているパッケージをインストール
brew install terminal-notifier jq

# 通知スクリプトを手動テスト
~/.claude/scripts/notify.sh "Test" "This is a test notification"
```

### 通知が表示されない（Linux）

**症状**: Claude Codeのフックが実行されても、Linuxの通知が表示されない

**原因**: `notify-send`（libnotify）がインストールされていない、または `jq` が不足

**診断:**

```bash
# notify-send のインストール確認
which notify-send

# jq のインストール確認
which jq
```

**解決方法:**

```bash
# Debian/Ubuntu系
sudo apt install libnotify-bin jq

# Arch系
sudo pacman -S libnotify jq

# 通知スクリプトを手動テスト
~/.claude/scripts/notify.sh "Test" "This is a test notification"
```

### statuslineが正しく表示されない

**症状**: Claude Codeのstatuslineに情報が表示されない、またはエラーが出る

**原因**: `ccstatusline` が PATH で解決できない、または node ランタイム未導入

**診断:**

```bash
# ccstatusline の解決確認
command -v ccstatusline || mise which ccstatusline

# 実データを流して単体テスト
echo '{"model":{"display_name":"Opus"},"workspace":{"current_dir":"'"$PWD"'"},"context_window":{"used_percentage":42,"context_window_size":200000}}' | ccstatusline
```

**解決方法:**

```bash
# ccstatusline は mise の npm バックエンドツール（config.toml で宣言）。
# node バージョン非依存の install dir に入るため、どのリポジトリの node pin でも
# PATH に載る。再導入は config.toml 由来の一括インストールで十分。
mise install

# 個別に入れ直したい場合
mise use -g npm:ccstatusline
```

**cz-emoji が見つからない / commitizen がアダプタ読込で失敗する場合:**

cz-emoji は bin を持たないアダプタなので npm バックエンドツールにできず、node バージョン非依存の
固定 prefix `~/.local/share/cz-emoji/lib/node_modules/cz-emoji`（`~/.czrc` が絶対パスで参照）に置く。
この場所は LTS node の昇格でも移動しないため通常は壊れない。手動で削除した等で欠けたら再導入する。

```bash
chezmoi apply   # run_onchange の再実行で再導入。または手動で:
mise exec node@lts -- npm install --global --prefix "${HOME}/.local/share/cz-emoji" cz-emoji
```

## Ambient Context / Obsidian連携

`ambient-daily`（`~/.local/bin/ambient-daily`）が毎朝 06:00 に、LaunchAgent（`jp.co.sforzando.ambient-daily`）から専用アプレット `~/Applications/AmbientDaily.app` 経由で起動する。
今日より前の直近 7 日のうち記録がある日について、次の順に処理する。

1. Ambient Context の `control.sock` に `ingest_day` を送って KB 作成を依頼し、`KB/<日付>/manifest.md` で成否を判断する（KB が記録より新しければ依頼しない。`rejected` が残っていれば作り直しを強制する）。
2. タイムライン（記録の見出し）・KB・保管庫のタグ一覧とノート名一覧を `claude -p --safe-mode --json-schema …` に渡し、決まった形の JSON を受け取る。
3. JSON をスクリプトが Markdown に組み立て、Daily Note の `<!-- ambient-context:start -->` 〜 `end` の範囲だけを置き換える。
4. すべての Daily Note について、「時間の使い方」の行から円グラフ・細切れ度・フロントマターの数値を AI なしで描き直す。
5. 終わった週・月のうち直近 7 日と重なるものについて、週・月のノートを作る。既存の週・月のノートは、グラフと表だけを毎朝描き直す。

設計の理由:

- Ambient Context への依存は `read_timeline()` と `ensure_kb()` の 2 関数に閉じ込めている。記録ツールを替えるときはこの 2 つを差し替える。
- 書式は AI ではなくスクリプトが決める。時刻は記録の境界に寄せ、太字・`#語`・裸の URL やメールアドレスは整形で取り除く。
- Obsidian Linter に書き換えられない形で出す（`created`・`modified` を Linter と同じ形式で書き、H1 は日付、見出しは日本語か Title Case）。
- 範囲の 2 行目 `<!-- ambient-daily: in=<ハッシュ> out=<ハッシュ> tags=… -->` に入力のハッシュ・書いたときの管理範囲のハッシュ・このスクリプトが付けたタグを記録し、入力が同じなら AI を呼ばない。作り直すときは、このスクリプトが付けたタグだけを外す。
- 管理範囲が `out` のハッシュと違えば「手で直した」とみなし、`--force` を付けない限り AI で作り直さない（ログに `edited by hand; left alone` と出る）。グラフと数値は手で直した行に追従する。

### 時間の使い方のグラフ・週と月のノート

- 分類は `~/.config/ambient-daily/categories.md`（ソースは `private_dot_config/ambient-daily/categories.md`）で決める。1 行 1 分類で `- 名前 · #色 · 定義`、並び順が凡例・表の列・フロントマターの順になる。
  変えると直近 7 日のノートが次の朝に作り直され、それより前は `--force` で作り直すまで古い分類のまま残る（グラフでは一覧の後ろに灰色で数える）。
- 分類ごとの時間は「時間の使い方」の区間の長さの合計。区間は重ならないようスクリプトが削る。
- 細切れ度 = その日の記録（`Days/<日付>/apps.md` の見出し）で隣り合う見出しのアプリが変わった回数 ÷ 記録された時間（各見出しの長さの合計、0 分は 1 分）。記録が 1 時間未満の日は出さない。
- グラフは保管庫の `_assets/ambient-daily/`（`ac-day-<日付>.svg`・`ac-week-<週>.svg`・`ac-month-<月>.svg`）。週と月のノートは日のノートと同じ月のフォルダに置く。週は `Daily/2026-11/2026-W48.md`（ISO 週、月曜始まり。月をまたぐ週は木曜日のある月に入る）、月は `Daily/2026-11/2026-11.md`。
- 週・月のノートは終わった期間だけ作る。月は、月末の日を含む週が終わった翌朝に作る（月の要約は週の要約から書くため）。分類名は漢字など 2 文字に限る（それ以外の行は無視してログに出す）。要約の入力は、週は各日の概要と成果、月は各週の要約で、数値は含めない（分類を手で直しても要約は作り直さない）。

```bash
# 特定の週・月だけを作る（入力が同じでも作り直すなら --force、確認だけなら --dry-run）
~/.local/bin/ambient-daily --week 2026-W48
~/.local/bin/ambient-daily --month 2026-11

# 分類を付け直すため、過去の Daily Note をすべて作り直す（今日は除く。1〜2 時間かかる）
for d in $(ls ~/Documents/"Ambient Context"/Days); do
  [ "$d" = "$(date +%F)" ] || ~/.local/bin/ambient-daily --date "$d" --force
done

# その後、週と月のノートをさかのぼって作る（週は月より先に）
for w in $(seq 40 48); do ~/.local/bin/ambient-daily --week "2026-W$w"; done
~/.local/bin/ambient-daily --month 2026-10
```

### 表記の規則

アプリもスクリプトも、時刻と区切りを正規表現で読む。見た目が同じ別の文字が 1 つ混ざるだけで、行ごと読み落とされるか出力全体が不合格になるので、プロンプトと設定ファイルでは次の表記だけを使う。

| 用途 | 使う文字 | 混ざりやすい別の文字 |
|---|---|---|
| 時刻の範囲 `HH:MM-HH:MM` | ASCII ハイフン（U+002D） | en dash（U+2013）、全角ハイフン（U+FF0D）、`〜` |
| 項目の区切り ` · ` | 中点（U+00B7）と前後の半角スペース | 全角中黒（U+30FB、日本語入力の既定）、半角中黒（U+FF65） |
| 用語集の置き換え `` `A` → `B` `` | 矢印（U+2192） | `->`、`=>` |

- Ambient Context の入力（`Days/<日付>/apps.md` などの見出し）だけは en dash で範囲を書く。アプリ側の仕様なので、プロンプトでは例をすべてハイフンで書き、入力が en dash であることを文章で 1 回だけ伝える。
- スクリプトは読むときに en dash とハイフンの両方を受け付け、書くときはハイフンにそろえる。
- `categories.md` と `glossary.md`（Replace・Tag synonyms・Redundant tags・No link）で形の合わない行は、`categories: ignored …` / `glossary: ignored …` とログに出して無視する。Guidance 節はプロンプトに渡す文章なので対象外。

```bash
# Every look-alike in the prompts and config files (prints nothing when clean)
grep -n -E '[0-9]{2}:[0-9]{2}[–－〜][0-9]{2}:[0-9]{2}| ・ | ･ |`[^`]+` (->|=>) `' \
  ~/.local/share/chezmoi/assets/ambient-context/*.md \
  ~/.local/share/chezmoi/private_dot_config/ambient-daily/*.md
```

### Daily Noteに書き込まれない

**症状**: 朝になっても `Daily/YYYY-MM-DD.md` の「Ambient Context」節ができない、または更新されない

**原因**:

- `AmbientDaily.app` に「書類」と「iCloud Drive」へのアクセスが許可されていない。
  `run_onchange` がアプレットを作り直すと署名が変わり、許可が外れることがある
- その日の KB が使えない（下の「KB が欠けてノートが作られない」）
- `claude` のログイン切れや利用上限

**診断:**

```bash
# 正常に走った実行は毎回 "checked N days, generated M, skipped K, failed F, …" を 1 行残す。
# この行が増えていなければスクリプト自体が起動していない（許可ダイアログ待ちで止まっている等）
tail -n 20 ~/Library/Logs/ambient-daily.log

# 許可ダイアログ待ちで止まったアプレットが残っていないか
pgrep -fl AmbientDaily.app

# LaunchAgent が読み込まれているか
launchctl print "gui/$(id -u)/jp.co.sforzando.ambient-daily" | grep -E 'state|last exit'
```

**解決方法:**

```bash
# 手動で実行（許可ダイアログが出たら「許可」）
launchctl kickstart "gui/$(id -u)/jp.co.sforzando.ambient-daily"

# 特定の日だけ、入力が同じでも作り直す（ターミナルから。書き込まずに確認するなら --dry-run）
~/.local/bin/ambient-daily --date 2026-10-05 --force

# ダイアログが出ないまま拒否される場合は、許可をリセットしてから再実行
tccutil reset All jp.co.sforzando.ambient-daily
launchctl kickstart "gui/$(id -u)/jp.co.sforzando.ambient-daily"
```

> [!NOTE]
> `/usr/bin/python3` 自体にフルディスクアクセスを与えれば動くが、launchd から動くすべての Python スクリプトに
> ディスク全体の権限が及ぶため使わない。専用アプレットを挟んでいるのはこのため。

### KBが欠けてノートが作られない

**症状**: ログに `KB is not usable; the note is left alone until it is` と出て、その日のノートが作られない

**原因**:

- Ambient Context が起動していない（`control.sock` に繋がらない）
- KB 作成の取り込みが不合格になった。
  アプリは時刻を `\b\d\d:\d\d-\d\d:\d\d\b` で探し、Rust の正規表現では仮名・漢字も単語文字なので、`削除し13:21-13:22に` のように日本語にくっついた時刻は見つからず、出力全体が不合格になる
- 範囲が 1 つの時刻に縮んだ行（`メールを受信した 16:16`、`· 1m · 15:12 ·`）や、時刻のない要約行が 1 行でもあると、同じく出力全体が不合格になる。
  開始と終了が同じでも `15:48-15:48` と書けば通る。
  モデルの出力は毎回変わるため、同じ日が何度も続けて落ちることがある（2026-12-08 は `ingest-apps` で 2 回、`ingest-websites` で 1 回落ちた）
- `ingest-apps` が通っても、続く `ingest-websites` が落ちれば KB は使えない。
  `manifest.md` の `ingest_*.disposition` のどれか 1 つでも `rejected` なら対象になる

**診断:**

```bash
# Ledger はファイル名が「実行した日」、manifest は「対象の日」。対象日から追うなら manifest を見る
grep -n 'disposition' ~/Documents/Ambient\ Context/KB/2026-12-08/manifest.md
grep -n 'rejected' ~/Documents/Ambient\ Context/Ledger/*.md
ls ~/Library/Application\ Support/com.0x0000007a.ambientcontext/rejected/

# 改修版プロンプトが反映されていれば、何も出力されない（ingest-apps・ingest-messages・ingest-websites 以外は標準のまま）
diff -r ~/Library/Application\ Support/com.0x0000007a.ambientcontext/prompts/ \
  ~/.local/share/chezmoi/assets/ambient-context/ -x .markdownlint-cli2.jsonc
```

**解決方法:**

- Ambient Context を起動しておく。
- Agent タブで `ingest-apps`・`ingest-messages`・`ingest-websites` を `assets/ambient-context/` の同名ファイルに置き換える。
  次の実行で、`rejected` が残っている日は作り直しが強制される。
- 待たずに作り直すなら `~/.local/bin/ambient-daily --date <日付> --force`。
  それでも落ちるのはモデルの出力が毎回変わるためで、もう一度実行すれば通ることが多い

### 「unbalanced ambient-context markers」で失敗する

**症状**: 失敗通知が出て、ログに `unbalanced ambient-context markers` または `unreadable frontmatter` と記録される

**原因**: Daily Note 内の `<!-- ambient-context:start -->` / `<!-- ambient-context:end -->` の片方を消した・重複させた、またはフロントマターの閉じ `---` の後ろに空白や BOM がある。
スクリプトは管理範囲やフロントマターを特定できないノートを書き換えない

**解決方法:**

マーカーを対で戻すか、マーカー 2 行とその間を丸ごと削除する（削除した場合は末尾に追記し直される）。
フロントマターは閉じの `---` を単独の行に直す。

```bash
~/.local/bin/ambient-daily --date 2026-10-05 --force
```

### Markdownが崩れる・回帰テスト

**症状**: Daily Note が Markdownlint を通らない、見出しやリストが崩れる

**診断:**

```bash
# 整形処理の回帰テスト（launchd と同じ /usr/bin/python3 3.9 で動かす）
cd ~/.local/share/chezmoi
/usr/bin/python3 -m unittest discover -s tests -p test_ambient_daily.py

# Daily Note 自体の lint（Vault 直下の .markdownlint-cli2.jsonc が MD013 を無効化している）
cd ~/Library/Mobile\ Documents/iCloud~md~obsidian/Documents
markdownlint-cli2 "Daily/*.md"
```

**解決方法:**

崩れたノートの本文を再現するテストを `tests/test_ambient_daily.py` に足してから、`clean_text()` か `render_section()` を直す。
`/usr/bin/python3` は 3.9 なので、3.10 以降の構文は使えない。

## AgentDeck / Ulanzi D200X

Claude Code の状態を Ulanzi D200X のキーに出す。構成は 3 つで、置き場所と管理方法が違う。

| 構成要素 | 場所 | 管理 |
| --- | --- | --- |
| フック（12 イベント） | `~/.claude/settings.json` | chezmoi。全 Mac に配る |
| デーモン（`@agentdeck/bridge`） | mise の node@lts の global、LaunchAgent `dev.agentdeck.daemon` | `run_onchange_after_ulanzi-agentdeck.sh.tmpl`。`Ulanzi Studio.app` がある Mac だけ |
| Ulanzi プラグイン | `~/Library/Application Support/Ulanzi/UlanziDeck/Plugins/com.ulanzi.ulanzistudio.agentdeck.ulanziPlugin/` | Ulanzi Marketplace から手動 |

設計の理由:

- フックは `daemon.json` に `/health` が応答するデーモンが見つからなければ何も送らずに終了する（2.0.0 で `9120` への暗黙のフォールバックは廃止）ので、`settings.json` をテンプレート化せず全 Mac に置いている。
- フックの中身は `@agentdeck/setup` が生成するものと同一にしてある。`agentdeck daemon install` は同じ内容で書き直すだけなので、chezmoi の source とずれない。
- デーモンは `--loopback` で入れる。プラグインは同じ Mac から繋ぐだけなので、mDNS・LAN スキャン・BLE は使わない。
- スクリプトは `AGENTDECK_NO_CODEX_HOOKS=1` と `AGENTDECK_NO_OPENCODE_HOOKS=1` を付けて `daemon install` を実行する。付けないと `~/.codex/config.toml` と `~/.config/opencode/plugins/agentdeck.js` に書き込まれる。
- スクリプト先頭に `node --version` を埋め込んでいる。LTS が上がるとネイティブモジュール（node-pty、better-sqlite3）を入れ直すため、自動で再実行される。

### キーが OFFLINE のまま

**確認:**

```bash
launchctl print "gui/$(id -u)/dev.agentdeck.daemon" | grep -m1 "state ="
lsof -nP -iTCP:9120 -sTCP:LISTEN
tail ~/.agentdeck/daemon-stderr.log
```

**解決方法:**

デーモンが止まっていれば `launchctl kickstart -k "gui/$(id -u)/dev.agentdeck.daemon"` で起こす。
LaunchAgent ごと無ければ、スクリプトを再実行する（`chezmoi state delete-bucket --bucket=scriptState` は全スクリプトが再実行されるので避け、スクリプト本体に空行を足すなどして内容を変えてから `chezmoi apply`）。
キーにセッションが出ないときは、フックは起動時に読まれるので Claude Code のセッションを新しく開く。

### デーモンの導入スクリプトが失敗する

**症状1:** `sharp: Please add node-gyp to your dependencies` で `npm install` が失敗する。

Homebrew の libvips（netlify-cli の依存）があると、sharp がプリビルド版を使わずソースビルドに回る。
スクリプトは `SHARP_IGNORE_GLOBAL_LIBVIPS=1` を付けて回避している。手で入れるときも同じ環境変数を付ける。

**症状2:** `mise ERROR "agentdeck" couldn't exec process: Permission denied`

bridge 1.9.0 は `dist/cli.js` が実行権限なしで入る。LaunchAgent もこのファイルを直接実行するため、スクリプトで `chmod +x` している。

### アンインストール

```bash
mise exec node@lts -- agentdeck daemon uninstall      # LaunchAgent を外す
mise exec node@lts -- npm uninstall --global @agentdeck/bridge
rm -rf ~/.agentdeck
```

フックは source の `private_dot_claude/settings.json` から `AGENTDECK_PORT` を含むエントリを消して `chezmoi apply` する。
プラグインは Ulanzi Studio から削除する。

## cmux Workspace 同期

`cmux-sync` は cmux のサイドバー（順序・タイトル・色・CWD・グループ・ピン・選択位置）を iCloud Drive 経由で Mac 間に運ぶ。使い方は [README](./README.md#sync-cmux-workspaces)。

| 置き場所 | 中身 |
| --- | --- |
| `~/Library/Mobile Documents/com~apple~CloudDocs/cmux-sync/snapshot.json` | `push` が書く同期データ。2 台で共有 |
| `~/.local/state/cmux-sync/before-pull.json` | `pull` 直前の受け側レイアウト。1 つ前は `before-pull.prev.json` |
| `~/.local/state/cmux-sync/last-pull.log` | 直近の `pull` の結果 |
| `~/.config/cmux/cmux.json` | Command Palette の `actions`（chezmoi 管理） |

設計の理由:

- `pull` は受け側の Workspace を突き合わせず、全部作り直す。2 台で Workspace の UUID が別々に採番されるため、対応付けをしない方が単純で壊れにくい。
- 古い Workspace を閉じるのは、作成・グループ化・並べ替えがすべて成功した後だけ。途中で失敗しても元の Workspace は全部残る。実行元の Workspace は最後に閉じる。
- 動いているプロセスがある Workspace は `close-workspace --force` で閉じる。`--force` 無しだと `confirmation_required` で拒否される。
- cmux 0.65.1 の `new-workspace` は `--json` を付けても `OK workspace:<n>` しか返さないので、ref を ID として使う。グループのメンバーも ref（`member_workspace_refs`）で表される。

### リポジトリが clone されず親ディレクトリで開く

**症状:** `pull` 後の通知やログに `clone failed: github.com/<owner>/<repo>` が出て、その Workspace が `~/Workspace/github.com/<owner>` などで開く。

**原因:** macOS の git は GitHub の認証情報を osxkeychain から `useHttpPath = true` で、つまりリポジトリ単位で引く。一度も clone したことのないプライベートリポジトリには項目が無い。`cmux-sync` は認証プロンプトで固まらないよう `GIT_TERMINAL_PROMPT=0` で `ghq get` するので、そのまま失敗扱いになる。

**解決方法:**

```bash
gh repo clone <owner>/<repo> ~/Workspace/github.com/<owner>/<repo>
```

gh の認証で通る。clone 後にもう一度 `pull` するか、その Workspace の CWD を移動する。

### pull を取り消したい

```bash
cmux-sync pull --from ~/.local/state/cmux-sync/before-pull.json
```

取り消しの pull 自体も直前のレイアウトを退避するので、`before-pull.json` は上書きされる。元のレイアウトは `before-pull.prev.json` に 1 世代残る。
戻るのは並び・タイトル・色・グループ・CWD だけで、閉じたシェルや Claude Code のセッションは戻らない。

### push が「nothing was pushed」で失敗する

`ghq root` か cmux の読み取り（`workspace list` / `workspace-group list` / `tree`）が失敗している。iCloud 上の前回のスナップショットは書き換わっていない。

```bash
ghq root
CMUX_QUIET=1 cmux workspace list --json | head
```

cmux の外（Tailscale SSH など）から実行するとソケットに繋がらないことがあるので、cmux のターミナルで実行する。

### パレットのコマンドが Claude Code に入力される

cmux.json の `commands`（シェル型）は、コマンド文字列をフォーカス中のターミナルに打鍵する。フォーカスが Claude Code だとプロンプトに入力される。
`cmux-sync` は `actions` の `type: "command"` と `target: "newTabInCurrentPane"` で定義し、新しいタブで実行している。`commands` に戻さない。
また 0.65.1 では `actions` の `confirm: true` が効かなかったので、確認は `cmux-sync pull` 自身の `y/N` で取る。

## ツール別の問題

### Homebrew / Linuxbrewの問題

**症状**: `brew doctor` でエラーや警告が表示される

**一般的な解決方法:**

```bash
# Homebrewの診断
brew doctor

# Homebrewのアップデート
brew update

# 壊れたシンボリックリンクの修復
brew cleanup

# 権限の修復（macOS）
sudo chown -R $(whoami) $(brew --prefix)/*
```

### topgradeの更新が失敗する

**症状**: `topgrade` 実行時に特定のツールの更新が失敗する

**原因**: `.config/topgrade.toml` の設定で一部のツールが無効化されていない

**解決方法:**

```bash
# topgrade設定を編集
chezmoi edit ~/.config/topgrade.toml

# 失敗するツールを無効化（例: helix）
[misc]
disable = ["helix"]

# 適用
chezmoi apply
```

> [!NOTE]
> `.config/topgrade.toml` では既にhelixが無効化されています。

### Zellijプラグインの問題

**症状**: Zellijのプラグイン（zjstatus、zsm.wasm）がロードされない

**原因**: プラグインがダウンロードされていない、またはパスが正しくない

**診断:**

```bash
# プラグインファイルが存在するか確認
ls -la ~/.config/zellij/plugins/
```

**解決方法:**

```bash
# プラグインを手動でダウンロード
mkdir -p ~/.config/zellij/plugins

# zjstatus
curl -L https://github.com/dj95/zjstatus/releases/latest/download/zjstatus.wasm \
  -o ~/.config/zellij/plugins/zjstatus.wasm

# Zellijを再起動
zellij kill-all-sessions
```

> [!WARNING]
> `config.kdl` 内のプラグインパス（`/Users/suzuki/...`）がハードコードされています。
> 他のマシンでは動作しない可能性があります。

### Neovimの問題

**症状**: Neovimでプラグインがロードされない、またはエラーが表示される

**診断:**

```bash
# lazy.nvimの状態を確認
nvim
:Lazy

# プラグインの同期
:Lazy sync
```

**解決方法:**

```bash
# lazy.nvimのキャッシュをクリア
rm -rf ~/.local/share/nvim/lazy

# Neovimを再起動してプラグインを再インストール
nvim
:Lazy restore
```

### フォントが正しく表示されない

**症状**: ターミナルで絵文字やアイコンが文字化けする

**原因**: Nerd Fontがインストールされていない

**解決方法:**

**macOS:**

```bash
# Brewfileに既に含まれているはず
brew install font-hackgen-nerd font-mononoki-nerd-font

# ターミナル（Ghostty等）でフォントを設定
# ~/.config/ghostty/config で font-family を確認
```

**Linux:**

```bash
# フォントをダウンロード
mkdir -p ~/.local/share/fonts
cd ~/.local/share/fonts

# HackGen Nerd Font をダウンロード（例）
wget https://github.com/ryanoasis/nerd-fonts/releases/download/v3.0.2/HackGen.zip
unzip HackGen.zip
rm HackGen.zip

# フォントキャッシュを更新
fc-cache -fv
```

## Linux固有の問題

### 日本語入力（fcitx5）が機能しない

**症状**: Linux環境で日本語入力ができない

**原因**: fcitx5がインストールされていない、または環境変数が設定されていない

**解決方法:**

```bash
# fcitx5を手動でインストール（run_once_install-fcitx5.shが失敗した場合）
bash ~/.local/share/chezmoi/.chezmoiscripts/run_once_install-fcitx5.sh.tmpl

# または手動でインストール
sudo apt install fcitx5 fcitx5-mozc

# 環境変数を設定（.zprofileに既に含まれているはず）
echo $GTK_IM_MODULE
echo $QT_IM_MODULE
echo $XMODIFIERS

# fcitx5を起動
fcitx5 &
```

### Docker Desktopの権限問題

**症状**: `docker` コマンド実行時に権限エラーが表示される

**原因**: ユーザーが `docker` グループに追加されていない

**解決方法:**

```bash
# dockerグループに追加
sudo usermod -aG docker $USER

# ログアウトして再ログイン
# または、グループを一時的に適用
newgrp docker

# 確認
docker ps
```

### SSH/VNCサービスの設定

**症状**: Linux環境でSSH/VNCサービスが起動していない

**原因**: `run_once_after_setup-linux-services.sh` が正しく実行されていない

**解決方法:**

```bash
# スクリプトを手動実行
bash ~/.local/share/chezmoi/.chezmoiscripts/run_once_after_setup-linux-services.sh.tmpl

# サービスの状態を確認
sudo systemctl status ssh
sudo systemctl status x11vnc

# サービスを手動で起動
sudo systemctl enable ssh
sudo systemctl start ssh
```

## 診断コマンド集

### 環境確認

```bash
# chezmoi の診断
chezmoi doctor

# Homebrewの診断
brew doctor

# Sheldonの状態確認
sheldon source

# PATH確認
echo $PATH
which brew
which zsh
which starship
```

### プロファイリング

```bash
# Zsh起動時間の測定
time zsh -i -c exit

# Zshプロファイリング（.zshrcの10-11行目をアンコメント）
# zmodload zsh/zprof
# ...
# zprof

# 新しいシェルを起動すると、処理時間が表示される
exec zsh
```

### chezmoi状態確認

```bash
# 管理されているファイル一覧
chezmoi managed

# 管理されていないファイル一覧
chezmoi unmanaged

# 変更があるファイル
chezmoi status

# 詳細ログ付きで適用
chezmoi apply -v
```

### ログ確認

```bash
# システムログ（macOS）
log show --predicate 'process == "zsh"' --last 10m

# システムログ（Linux）
journalctl -u ssh --since "10 minutes ago"

# Claude Codeのフック実行ログ
# （標準出力に表示される）
```

**関連ドキュメント:**

- [README.md](./README.md) - 初期セットアップガイド
- [MIGRATION.md](./MIGRATION.md) - Preztoからの移行ガイド
