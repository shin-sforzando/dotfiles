## Add Homebrew taps
tap "rhysd/hgrep", "https://github.com/rhysd/hgrep"
tap "satococoa/tap"
tap "stablyai/orca"

## Install Packages
# Simple, modern file encryption; age-keygen creates the 1Password-held backup recipient for fnox
brew "age"

# YubiKey PIV plugin for age; fnox's age provider spawns it from PATH to encrypt and decrypt
brew "age-plugin-yubikey"

# The magical shell history
brew "atuin"

# Clone of cat(1) with syntax highlighting and Git integration
brew "bat"

# CLI utility for displaying current network utilization
brew "bandwhich"

# Greps through binaries from various OSs and architectures
brew "bingrep"

# A cross-platform graphical process/system monitor aka. btm
brew "bottom"

# Surfaces wasted tokens and recurring friction in Claude Code usage; https://github.com/lambdalisue/cclens
brew "lambdalisue/cclens/cclens"

# GNU File, Shell, and Text utilities, installed only for `timeout`: agents
# kept writing `timeout N cmd` and failing on macOS, which lacks one. Homebrew
# links commands macOS lacks (timeout) unprefixed and g-prefixes the rest, so
# BSD ls/sed/stat stay in front. Never add gnubin to PATH: agents write BSD
# syntax on macOS
brew "coreutils"

# Get a file from an HTTP, HTTPS or FTP server
brew "curl"

# Reviewer for Coding Assistant; https://crit.md
brew "crit"

# A tool that allows any two computers to simply and securely transfer files.
brew "croc"

# Top-like interface for container metrics.
brew "ctop"

# A modern runtime for JS and TS
brew "deno"

# Unclutter your .profile
brew "direnv"

# du + rust = dust, like du but more intuitive
brew "dust"

# Modern, maintained replacement for ls
brew "eza"

# Simple, fast and user-friendly alternative to find
brew "fd"

# Play, record, convert, and stream audio and video
brew "ffmpeg"

# Encrypted secrets in git, decrypted with YubiKey-backed age keys; https://fnox.jdx.dev
brew "fnox"

# A command-line fuzzy finder
brew "fzf"

# A nonsense activity generator
brew "genact"

# A syntax-highlighting pager for git, diff, and grep output
brew "git-delta"

# GnuPG
brew "gnupg"

# User-friendly command-line HTTP client
brew "httpie"

# Display bandwidth usage on an interface
brew "iftop"

# SSL/TLS cryptography library
brew "openssl"

# Infamous electronic fortune-cookie generator
brew "fortune"

# GitHub official CLI
brew "gh"

# The Go Programming Language
brew "go"

# Remote repository management made easy
brew "ghq"

# Distributed revision control system
brew "git"

# Git extension for versioning large files
brew "git-lfs"

# Bash-tool to store the private data inside Git
brew "git-secret"

# Prevents you from committing sensitive information to Git
brew "git-secrets"

# Regular Expression generator
brew "grex"

# A post-modern modal text editor written in Rust
brew "helix"

# Agent multiplexer that lives in your terminal; https://herdr.dev
brew "herdr"

# Simple hex viewer
brew "hexyl"

# Human-friendly GREP
brew "hgrep"

# Tools and libraries to manipulate images in many formats
brew "imagemagick"

# Lightweight and flexible CLI JSON processor
brew "jq"

# TUI for rsync; https://github.com/westpoint-io/lazyrsync
brew "lazyrsync"

# Terminal Markdown previewer; https://github.com/rivolink/leaf
brew "leaf-md"

# The fastest polyglot Git hooks manager out there
brew "lefthook"

# Pager program similar to more
brew "less"

# The Log File Navigator
brew "lnav"

# Dev tools version manager
brew "mise"

# CLI tool for saving complete web pages as a single HTML file
brew "monolith"

# Clean, uninstall, analyze, optimize, and monitor your Mac; https://github.com/tw93/mole
brew "mole"

# Remote terminal application
brew "mosh"

# My TraceRoute
brew "mtr"

# An interactive cheatsheet tool for the CLI and application launchers
brew "navi"

#Network forensics that fits in your terminal
brew "matthart1983/tap/netwatch"

# NCurses Disk Usage
brew "ncdu"

# Ambitious Vim-fork focused on extensibility and agility
brew "neovim"

# Network Kanji code conversion Filter (NKF)
brew "nkf"

# feature rich terminal pager
brew "ov"

# Swiss-army knife of markup format conversion
brew "pandoc"

# CLI tool to generate, analyze, convert and manipulate colors
brew "pastel"

# Terminal pixel-art office for AI coding agents; injects hooks into ~/.claude/settings.json
brew "pixtuoid"

# procs is a replacement for ps
brew "procs"

# CLI task management tool for sequential and parallel execution
brew "pueue"

# Search tool like grep and The Silver Searcher aka. rg
brew "ripgrep"

# rga: ripgrep, but also search in PDFs, E-Books, Office documents, zip, tar.gz, etc.
brew "ripgrep-all"

# Utility that provides fast incremental file transfer
brew "rsync"

# sd - s[earch] & d[isplace] like sed
brew "sd"

# Fast Zsh plugin manager
brew "sheldon"

# Static analysis for shell scripts; run on staged *.sh by lefthook
brew "shellcheck"

# Shell script formatter
brew "shfmt"

# Cross-shell prompt for astronauts
brew "starship"

# Modern Task runner written in Go
brew "go-task"

# OCR (Optical Character Recognition) engine
brew "tesseract"

# A very fast implementation of tldr in Rust: Simplified, example based and community-driven man pages
brew "tealdeer"

# Programmatically correct mistyped console commands
brew "thefuck"

# Text interface for Git repositories
brew "tig"

# Keeping your system up to date mostly involves invoking more than a single package manager
brew "topgrade"

# CLI translator using Google Translate and more
brew "translate-shell"

# Source code spell checker; enforces en-US spelling on staged files via lefthook
brew "typos-cli"

# Ultra fast grep with interactive TUI
brew "ugrep"

# Source code beautifier
brew "uncrustify"

# Extremely fast Python package installer and resolver
brew "uv"

# Tool for watching a path and runs a command
brew "watchexec"

# Internet file retriever
brew "wget"

# Git worktree manager with automatic path generation and hooks; https://github.com/satococoa/wtp
brew "satococoa/tap/wtp"

# Blazing fast terminal file manager written in Rust
brew "yazi"

# Yubikey Manager
brew "ykman"

# A workspace and terminal multiplexer
brew "zellij"

# In terminal graphical metrics for your *nix system written in Rust
brew "zenith"

# Smarter cd command
brew "zoxide"

# UNIX shell (command interpreter)
brew "zsh"

## macOS only
if OS.mac?
  # macOS-specific formulae
  brew "m-cli"              # Swiss-army Knife for macOS
  brew "mas"                # Mac App Store CLI interface
  brew "terminal-notifier"  # Send macOS User Notifications from the CLI

  # Window border tool for macOS; https://github.com/FelixKratz/JankyBorders
  brew "FelixKratz/formulae/borders"

  ## Install Cask Packages
  # Password manager
  cask "1password"
  cask "1password-cli"

  # Uninstaller for Mac applications
  cask "appcleaner"

  # AI-powered voice assistant
  cask "aqua-voice"

  # AI assistant desktop app
  cask "claude"
  cask "claude-code@latest"

  # Menu bar app for AI assistants; https://github.com/tddworks/ClaudeBar
  cask "claudebar"

  # The terminal built for multitasking LLM
  cask "cmux"

  # Application containers platform
  cask "docker-desktop"

  # AI-powered translator
  cask "deepl"

  # Diagram editor; installed for its CLI, which runs the ELK auto-layout and
  # PNG/SVG/PDF export passes the drawio skill relies on
  cask "drawio"

  # Cloud storage and file synchronization
  cask "dropbox"

  # Note-taking and organization app
  cask "evernote"

  # Japanese fonts
  cask "font-genshingothic"
  cask "font-hackgen-nerd"
  cask "font-mononoki-nerd-font"
  cask "font-noto-nerd-font"
  cask "font-udev-gothic-nf"

  # Terminal emulator that uses platform-native UI and GPU acceleration
  cask "ghostty"

  # GL-iNet KVM Client
  cask "glkvm"

  # Web browser
  cask "google-chrome"

  # GPG Suite without Mail plugin
  cask "gpg-suite-no-mail"

  # Find keyboard shortcut conflicts; https://github.com/wunderlandmedia/hotkeyclash
  cask "wunderlandmedia/tap/hotkeyclash"

  # Image optimization tool
  cask "imageoptim"

  # Logicool Options+
  cask "logi-options+"

  # Zip archiver for Windows compatibility
  cask "macwinzipper"

  # Markdown-based knowledge base
  cask "obsidian"

  # Agent development environment: one git worktree per task, agents in parallel
  cask "stablyai/orca/orca"

  # Text actions and productivity tool
  cask "popclip"

  # Launcher and productivity tool
  cask "raycast"

  # The Ultimate CSV Editor
  cask "smoothcsv"

  # Native screenshots, recording, annotation, and editing from the menu bar
  cask "snapzy"

  # System monitor for the menu bar
  cask "stats"

  # Inspect macOS installer packages
  cask "suspicious-package"

  # Database management tool
  cask "tableplus"

  # Mesh VPN and secure network (OSS tailscaled: CLI + daemon, supports Tailscale SSH server)
  brew "tailscale"
  # cask "tailscale"  # GUI build does not support the Tailscale SSH server, so we use the formula

  # File transfer client
  cask "transmit"

  # Code editor
  cask "visual-studio-code"

  # Web browser
  cask "vivaldi"

  # Free and open source multimedia player
  cask "vlc"

  # Multi-account browser workspace
  cask "wavebox"

  # YubiKey management tool
  cask "yubico-authenticator"

  ## Install App Store Packages
  # Quick preview for images and files
  mas "iPreview", id: 1519213509

  # Package tracking app
  mas "Deliveries", id: 290986013
end
