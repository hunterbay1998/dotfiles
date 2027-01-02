import subprocess 

def run(cmd):
    result = subprocess.run(cmd, text=True, check=True)
    return result


run(["echo", "bailey"])
