# Shell

## Check current shell
```bash
echo $SHELL
```

## Install zsh
```bash
sudo pacman -S zsh
```

## Change shell to zsh
```bash
chsh -s /bin/zsh
```
Log out and back in for it to take effect.

## Install Powerlevel10k
From the repos:
```bash
sudo pacman -S zsh-theme-powerlevel10k
```
Then add to `.zshrc`:
```bash
source /usr/share/zsh-theme-powerlevel10k/powerlevel10k.zsh-theme
```

Or clone it from git (gets updates sooner):
```bash
git clone --depth=1 https://github.com/romkatv/powerlevel10k.git ~/.local/share/powerlevel10k
```
and source `~/.local/share/powerlevel10k/powerlevel10k.zsh-theme` instead. Update it with `git -C ~/.local/share/powerlevel10k pull`.
Run the configurator:
```bash
p10k configure
```

## Install plugins
```bash
sudo pacman -S zsh-autosuggestions zsh-syntax-highlighting zsh-history-substring-search zsh-completions
paru -S fzf-tab
```
`fzf-tab` is from the AUR, so it needs [[paru]].

Then add to `.zshrc`:
```bash
source /usr/share/zsh/plugins/fzf-tab/fzf-tab.plugin.zsh
source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
source /usr/share/zsh/plugins/zsh-history-substring-search/zsh-history-substring-search.zsh
```
Order matters: `fzf-tab` goes before autosuggestions, and syntax highlighting near the end.

## Install zoxide and fzf
```bash
sudo pacman -S zoxide fzf
```
Then add to `.zshrc`:
```bash
eval "$(zoxide init zsh)"
source /usr/share/fzf/key-bindings.zsh
source /usr/share/fzf/completion.zsh
```
