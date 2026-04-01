# tmux-clever-history
Keep track of tmux window history and provide navigate them.

Unreviewed AI-generate code. However I use it.

## Motivations
Toggle is great. But sometimes you want to toggle between three things.


## Installation
pipx install tmux-clever-history

Add the following to your `tmux.conf`

```
set-hook -g after-select-window "run-shell 'tmux-clever-history hook #{last_window_id}'"
```

## Usage

Add this to your `tmux.conf`

```
bind-key h run-shell "tmux-clever-history 1" # go to previous item, place current window in hisotry
bind-key H run-shell "tmux-clever-history --unique 1 2" # to to second most recent tab, pace previous item in history
```

## Improvements
If you want to vibe code an improvement in a nice way. Release it as tmux-clever-history-whatever, open an issue on github and tell me what features you added.
