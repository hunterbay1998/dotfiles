import subprocess

def fzf(items):
    result= subprocess.run(
        ["fzf"], 
        input="\n".join(items),
        stdout=subprocess.PIPE,
        text=True
    )
    return result.stdout.strip()

keybinds = []


choice = fzf({
    "noctalia launcher = super + space" 
    })


print(choice)
