# Practice: calling functions
#
# A 1.0 meter sword has an attack area of 3.14 square meters.
# Bug: spear_area is always 0.
# Fix it by calling area_of_circle with spear_length as the input,
# and store the result in spear_area.


def area_of_circle(r):
    pi = 3.14
    result = pi * r * r
    return result


sword_length = 1.0
spear_length = 2.0

sword_area = area_of_circle(sword_length)
spear_area = 0  # fix this line

print(f"Sword length: {sword_length}m, attack area: {sword_area}m^2")
print(f"Spear length: {spear_length}m, attack area: {spear_area}m^2")
