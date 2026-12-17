
from pathlib import Path

#for p in Path().iterdir():
#    print(p)


my_dir = Path("Directory_1")
my_file = Path("file_1.txt")


new_file = my_dir.joinpath("new_file.txt") 

#.joinpath us instead of / 
#.stem removes file extention e.g test.txt to test
#.suffix shows only the file extention 
#.exists shows if file or dir exists
#.parent (need more info)

print(my_dir.parent.absolute)
print(my_file.parent)
print(new_file.parent.parent)

