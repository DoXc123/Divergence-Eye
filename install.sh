#!/bin/sh
# Install Divergence-Eye for the current user, or update it. No root, no packages, nothing outside your home folder.
#   curl -fsSL https://raw.githubusercontent.com/DoXc123/Divergence-Eye/main/install.sh | sh
# Optional settings: EYE_HOME (program folder), EYE_BIN (command folder), EYE_SOURCE (Git URL or path), EYE_REF (branch).
set -eu

say() { printf '%s\n' "$*"; }
fail() { printf 'Divergence-Eye was not installed: %s\n' "$*" >&2; exit 1; }
quoted() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }
recent() { "$1" -I -c 'import sqlite3, sys; sys.exit(sys.version_info < (3, 12))' >/dev/null 2>&1; }

find_python() {
    if [ -n "${DIVERGENCE_EYE_PYTHON:-}" ]; then
        recent "$DIVERGENCE_EYE_PYTHON" && command -v "$DIVERGENCE_EYE_PYTHON"
        return
    fi
    for candidate in python3 python3.14 python3.13 python3.12; do
        if recent "$candidate"; then command -v "$candidate"; return; fi
    done
    if command -v uv >/dev/null 2>&1; then
        candidate=$(uv python find '>=3.12' 2>/dev/null) || return 1
        recent "$candidate" && printf '%s\n' "$candidate"
        return
    fi
    return 1
}

# Everything runs from main, so a download that stops halfway runs nothing.
main() {
    [ -n "${HOME:-}" ] || fail "HOME is not set."
    source=${EYE_SOURCE:-https://github.com/DoXc123/Divergence-Eye.git}
    ref=${EYE_REF:-main}
    home=${EYE_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/divergence-eye}
    bin=${EYE_BIN:-$HOME/.local/bin}
    case $home in /*) ;; *) fail "EYE_HOME must be an absolute path." ;; esac
    case $bin in /*) ;; *) fail "EYE_BIN must be an absolute path." ;; esac

    case $(uname -s) in
        Linux|Darwin) ;;
        *) fail "it runs on Linux, macOS, or Windows through WSL. On Windows, run this inside WSL." ;;
    esac
    git --version >/dev/null 2>&1 || fail "install Git, then run this again."
    export GIT_TERMINAL_PROMPT=0  # A missing or private source should fail, not ask for a password.
    python=$(find_python) ||
        fail "it needs Python 3.12 or newer. Install it (for example: brew install python, sudo apt install python3, or uv python install 3.13), then run this again."
    # A virtual environment can be deleted later, so keep the Python it was made from.
    python=$("$python" -I -c 'import sys; print(getattr(sys, "_base_executable", None) or sys.executable)')

    command=$bin/eye
    if [ -e "$command" ] || [ -L "$command" ]; then
        grep -q '^# Divergence-Eye launcher' "$command" 2>/dev/null ||
            fail "$command belongs to something else. Set EYE_BIN to another folder."
    fi

    if [ -e "$home" ]; then
        [ -f "$home/bin/eye" ] && [ -d "$home/.git" ] || fail "$home exists and is not a Divergence-Eye install. Set EYE_HOME to another folder."
        [ -z "$(git -C "$home" status --porcelain)" ] || fail "$home has local changes. Move them out, then run this again."
        say "Updating Divergence-Eye in $home"
        git -C "$home" fetch --quiet --depth 1 "$source" "$ref" || fail "could not download $source."
        git -C "$home" checkout --quiet --detach FETCH_HEAD || fail "could not update $home."
    else
        say "Installing Divergence-Eye in $home"
        mkdir -p "$(dirname "$home")"
        part=$home.part.$$
        trap 'rm -rf "$part"' EXIT
        trap 'exit 1' HUP INT TERM
        git clone --quiet --depth 1 --branch "$ref" "$source" "$part" || fail "could not download $source."
        [ -f "$part/bin/eye" ] || fail "$source does not contain Divergence-Eye."
        mv "$part" "$home"
    fi

    mkdir -p "$bin"
    {
        say '#!/bin/sh'
        say '# Divergence-Eye launcher, written by install.sh'
        say "DIVERGENCE_EYE_PYTHON=\${DIVERGENCE_EYE_PYTHON:-$(quoted "$python")}"
        say '[ -x "$DIVERGENCE_EYE_PYTHON" ] || command -v "$DIVERGENCE_EYE_PYTHON" >/dev/null 2>&1 || unset DIVERGENCE_EYE_PYTHON'
        say '[ -z "${DIVERGENCE_EYE_PYTHON:-}" ] || export DIVERGENCE_EYE_PYTHON'
        say "exec sh $(quoted "$home/bin/eye") \"\$@\""
    } > "$command.part.$$"
    chmod 755 "$command.part.$$"
    mv "$command.part.$$" "$command"
    "$command" --help >/dev/null || fail "the installed command did not start. Run $command --help to see why."

    say "Installed the eye command in $bin"
    found=
    for client in claude codex opencode; do
        if command -v "$client" >/dev/null 2>&1; then found="$found $client"; fi
    done
    [ -n "$found" ] || say "No coding assistant found. You can still watch files locally and pair your phone."
    case ":$PATH:" in
        *":$bin:"*) ;;
        *)
            case ${SHELL:-} in */zsh) profile=.zshrc ;; */bash) profile=.bashrc ;; *) profile=.profile ;; esac
            say "Your shell does not look in $bin yet. Run this once:"
            add_path="export PATH=$(quoted "$bin"):\$PATH"
            say "  printf '%s\\n' $(quoted "$add_path") >> ~/$profile && $add_path"
            ;;
    esac
    say ""
    say "Run this in your project folder to open the guided cockpit"
    say "  eye open"
    say "Keep this terminal open while you choose a workflow and optionally connect your phone."
    say "For an offline replay, run eye demo start."
}

main "$@"
