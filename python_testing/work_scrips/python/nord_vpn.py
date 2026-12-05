import subprocess

#color codes for terminal output
green = "\033[32m"
red = "\033[31m"
r = "\033[0m"


def run(cmd):
    result = subprocess.run(
        cmd,
        text=True,
        check=True
    )

    return result


#main menu print page 
home_page = f"""
select a number
{green}|------------|{r}
{red}1.{r}status
{red}2.{r}connect
{red}3.{r}disconnect
{red}4.{r}countries
{red}5.{r}settings
{red}6.{r}login
{red}7.{r}popular countries
{green}|------------|{r}
\nexit script by typing {red}'quit'{r}
"""

#main command dictionary for nordvpn commands
status = {
    "1": ["nordvpn", "status"],
    "2": ["nordvpn", "connect"],
    "3": ["nordvpn", "disconnect"],
    "4": ["nordvpn", "countries"],
    "5": ["nordvpn", "settings"],
    "6": ["nordvpn", "login"],
}
#popular_countries page print for nordvpn
test = f"""
{green}|------------|{r}
{red}1.{r}Canada
{red}2.{r}United States
{red}3.{r}United Kingdom
{red}4.{r}Germany
{green}|------------|{r}
"""    

#popular countries dictionary for nordvpn
countries = {
    "1": "Canada",
    "2": "United_States",
    "3": "United_Kingdom",
    "4": "Germany", 
}


while True:
    try:
        choice = input(f"{home_page}\n> ")
        
        #status
        if choice == "1":
            run(status["1"])
        
        #connect
        elif choice == "2":
            run(status["2"])
            break
        
        #disconnect
        elif choice == "3":
            run(status["3"])
            break
        
        #countries
        elif choice == "4":
            run(status["4"])
        
            if input("Do you want to connect to a country? (y/n): ") == "y":
                country = input("Enter the country name: ").strip().replace(" ", "_")
                run(["nordvpn", "connect", country])

        elif choice == "5":
            run(status["5"])

        elif choice == "6":
            run(status["6"])

        elif choice == "7":
            print(test)
            number = input("> ")
            if number in countries:
                run(["nordvpn", "connect", countries[number]])
                break
            else:
                print("Invalid country number.")
                

        elif choice == "quit":
            break

        else:
            print("Invalid option. Please select a number from 1 to 7.")
            
    except KeyboardInterrupt:
        print("\nCancelled")
        break
    except subprocess.CalledProcessError:
        print("A nordvpn command failed, read the message above.")

