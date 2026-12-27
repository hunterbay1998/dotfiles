

try:
    choice = input("Enter an operator (+, -, *, /)\n> ")
    num1 = float(input("first number?\n> "))
    num2 = float(input("second number?\n> "))
    
    if choice == "+":
        result = num1 + num2
        print(result)
    

    elif choice == "-":
        result = num1 - num2
        print(result)

    elif choice == "*":
        result = num1 * num2
        print(result)

    elif choice == "/":
        result = num1 / num2
        print(result)

    else:
        print("invalid option")
        
except KeyboardInterrupt:
    print("\nCancelled")