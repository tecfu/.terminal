# Terminal Configuration Presets

## Scope

- Files
  - 256colors2.pl
    - Install 24 bit color support for virtual terminals
  - .alacritty.yml
    - Keymappings for alacritty
  - .bashrc
    - Prompt themes: `plain` (default), `powerline-multiline`, `powerline-multiline-host` — see "Prompt themes" below
  - custom.kmap
    - Remaps CAPS_LOCK to ESC in \*nix virtual terminal using `loadkeys`
  - .bash_completion.sh
    - Tmux autocompletion file
  - .inputrc
    - Custom key mappings
  - .profile
    - index for profile-\* files
  - profile-aliases-private.sh
    - Aliases that are specific to your machine or which you don't want public
  - profile-aliases-public.sh
    - Aliases that are useable on all your machines
  - profile-autocompletion.sh
    - General
      - Bash
    - Git
    - Terraform
    - Tmux
      - Bash: Uses https://github.com/imomaliev/tmux-bash-completion
  - profile-env.sh
    - Environment variables
  - profile-general.sh
    - General configuration, plus the `pathmunge`/`pathunmunge`/`pathstrip`/`path_dedup` PATH helpers
  - profile-vi-mode.sh
    - Puts terminal in vi mode key mappings
    - Adds some vim key mappings

## Installation

```
git clone https://github.com/tecfu/.terminal ~/.terminal
. ~/.terminal/INSTALL.sh
```

When Karen's source checkout is present at `~/Documents/GitHub/mise-browser/launch.sh`
(override with `KAREN_LAUNCH`), `INSTALL.sh` registers it as the desktop's default
HTTP/HTTPS handler. Shell and terminal link openers keep using generic `xdg-open`,
so they follow the desktop default instead of hard-coding a browser.

### Install Nerd Fonts

`INSTALL.sh` copies the bundled JetBrainsMono Nerd Font to `~/.local/share/fonts` and refreshes the font cache automatically on Linux and Mac.

Manual install (or if the bundled font is missing):

- Linux / Mac

  ```
  wget https://github.com/ryanoasis/nerd-fonts/releases/download/v2.1.0/JetBrainsMono.zip
  unzip JetBrainsMono.zip
  ```

  Then install `JetBrains Mono Regular Nerd Font Complete.ttf`

- Windows

  https://docs.microsoft.com/en-us/windows/terminal/tutorials/powerline-setup

  ```
  Install-Module posh-git -Scope CurrentUser
  Install-Module oh-my-posh -Scope CurrentUser -RequiredVersion 2.0.412
  Install-Module -Name PSReadLine -Scope CurrentUser -Force -SkipPublisherCheck
  ```

  Then use this font in your terminal DejaVu Sans Mono for Powerline

### OPTIONAL: Change keymap for virtual terminals

custom_keymap.kmap maps ESC to CAPS_LOCK

```bash
sudo loadkeys custom_keymap.kmap
echo "/usr/bin/loadkeys $HOME/custom_keymap.kmap" >> /etc/rc.local
```

See: https://superuser.com/questions/290115/how-to-change-console-keymap-in-linux

### OPTIONAL: Install 24 bit color support for virtual terminals

See:

https://github.com/tecfu/kmscon

### Checking your terminal for 256 colors

- Run the file ./256colors2.pl and check for tiled blocks that
  represent 256 colors in the output.

## PATH hygiene

Profile files are read twice in a login shell (`.profile`, then again by the
loader loop in `.bashrc`) and again by every nested bash, so a bare
`export PATH="$dir:$PATH"` leaves several copies of `$dir` behind and the PATH
grows without bound in long-lived sessions. Use the helpers from
`profile-general.sh` instead:

```sh
pathmunge "$HOME/.tool/bin" pre     # win over a system copy (default position)
pathmunge /opt/tool/bin post         # fall back after the system copy
pathunmunge "$HOME/.gone/bin"        # drop that exact entry
pathstrip ".asdf"                    # drop entries matching a substring
```

- `pre` moves the directory to the front even if a parent shell already listed
  it further back; `post` adds it only if it is missing.
- A directory that does not exist is skipped, so an uninstalled tool adds nothing.
- `.profile` and `.bashrc` finish with `path_dedup`, which collapses repeats
  inherited from the parent (pi, systemd, ssh) while keeping each directory's
  first occurrence.

## Prompt-completion bell for pi

pi writes a BEL byte to stdout when a prompt finishes (the extension in
`~/.pi/agent/extensions`), and the *terminal* decides what that byte sounds like.
That split is what makes it right over ssh: the byte rides the pty, so the local
terminal rings even though pi is running on another machine.

alacritty has no audible bell, so a window needs `bell.command` to turn the byte
into sound. Nothing goes into any alacritty config file - the bell is set per
window at runtime, through the socket alacritty itself exports:

```sh
pi-bell-on          # arm THIS alacritty window (silent no-op anywhere else)
pi-bell-off         # drop the runtime override again
pish box            # ssh, with this window armed first
```

- **pi running locally** arms its own window at startup and needs none of this.
  It knows which window it is in from `ALACRITTY_SOCKET` / `ALACRITTY_WINDOW_ID`.
- **pi over ssh** has no such variables - they describe the machine with the
  terminal - so the local shell must arm before connecting. `pish` does that, or
  call `pi-bell-on` yourself and then `ssh`; the arming lasts as long as the
  window.
- The override is per window: other windows of the same alacritty instance keep
  their own config, and the change disappears when the window closes.
- `pi-bell-on` does nothing if `bell.command` is already set, so a deliberate
  global setting is never overridden by accident. `PI_BELL_FORCE=1 pi-bell-on`
  overrides anyway.
- Player and sound are variables: `PI_BELL_PLAYER` (default `paplay`; `pw-play`
  exits 1 on this box) and `PI_BELL_SOUND` (default the freedesktop
  `complete.oga`).

`set bell-style none` in `.inputrc` silences readline's completion bell, so a pi
window rings for pi rather than for a tab press. vim and other BEL emitters in
the same window still ring - a bell belongs to a window, not to a program.

## Prompt themes

`.bashrc` ships two prompt themes, selected with `PROMPT_THEME`. Put it in
`~/.bashrc.local` (machine-specific, sourced at the end of `.bashrc`), e.g.:

```bash
PROMPT_THEME=powerline-multiline
```

### `plain` (default)

The builder at the top of `.bashrc` (`__ps1_build`). Single line:

```
user@host ~/path (git-branch *) [exit-status] [battery]
$
```

Built on git's own `git-sh-prompt` — no framework, no special font required.

### `powerline-multiline`

A self-contained re-creation of the oh-my-bash theme of the same name
(`__ps1_build_pml`). Two lines:

```
[venv][git][cwd]                ...right-aligned... [clock][battery][user]
[failed exit status] ❯
```

- Git block color reflects repo state: clean 25, staged 30, unstaged 92,
  dirty (both) 88; branch name or short SHA on detached HEAD.
- Battery shows always on machines with a battery, with a lightning bolt
  prefix while on AC power; colors turn amber at 25% and red at 5%.
- Shows `user@host` only over SSH.
- Responsive to the terminal width: on a narrow window right-side segments are
  shed in order (clock, then battery, then user) and a long cwd keeps only its
  tail (`…/structure/that/keeps/going/on`), so the two sides never overlap.
  The prompt re-renders when bash prints the next one (after `Enter`/a command)
  — resizing while idle at the prompt redraws nothing until then; bash cannot
  re-expand a displayed prompt (zsh's live `zle reset-prompt` has no bash
  equivalent: a WINCH trap fires, but readline repaints the stale expansion).
- Requires a powerline/nerd font for the arrow separators (U+E0B0 / U+E0B2)
  — see "Install Nerd Fonts" above. Without one you get hollow boxes.
- `THEME_CLOCK_FORMAT` (a strftime string) changes the clock format;
  default `%H:%M:%S`.

### `powerline-multiline-host`

Same layout as `powerline-multiline`, with a darkreader-style color scheme
unique to each machine: a hash of the hostname picks a hue, the statusbar
becomes a medium-dark tint of that hue, and all text becomes a light,
desaturated version of the same hue — so text is always readable, whatever
the hash picks. Git and battery state colors move from block background to
light text colors (clean 117, staged 80, unstaged 141, dirty 203, battery
low 114, others unchanged). The user segment always shows `user@host`
(plain `powerline-multiline` only does that over SSH).

- Needs a truecolor (24-bit) terminal; falls back to garbage colors on
  256-color-only terminals (check with `./256colors2.pl`).
- Colors are deterministic per hostname — same machine, same colors.
- Hash collisions between similarly named machines can land on close hues;
  saturation/lightness jitter (independent hash slices) keeps them apart.
  Same font requirement as `powerline-multiline`.

### Troubleshooting

- Search for a the source of an alias:

    ```
    ag 'alias vim' ~/.terminal/*
    ```
