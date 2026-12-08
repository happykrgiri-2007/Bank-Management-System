import json
import os
import random
import string


class Bank:
    database = "data.json"
    data = []

    # ---------- file handling ----------
    @classmethod
    def load_data(cls):
        cls.data = []
        if not os.path.exists(cls.database):
            return
        with open(cls.database, "r") as fs:
            content = fs.read().strip()
        if not content:
            return
        try:
            cls.data = json.loads(content)
        except json.JSONDecodeError:
            # Stop here, so a damaged file is not overwritten with empty data
            raise SystemExit(f"{cls.database} is damaged. Fix or rename it first.")
        for user in cls.data:  # PIN and phone are kept as text
            user["pin"] = str(user["pin"])
            user["Phone"] = str(user["Phone"])

    @classmethod
    def update(cls):
        with open(cls.database, "w") as fs:
            json.dump(cls.data, fs, indent=4)

    # ---------- helper methods ----------
    @classmethod
    def generate_account(cls):
        used = {user["accountNo"] for user in cls.data}
        while True:
            number = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
            if number not in used:
                return number

    @staticmethod
    def input_number(message):
        while True:
            value = input(message).strip()
            if value.isdecimal():
                return int(value)
            print("Please enter digits only.")

    @staticmethod
    def valid_pin(pin):
        return len(pin) == 4 and pin.isdecimal()

    @staticmethod
    def valid_phone(phone):
        return len(phone) == 10 and phone.isdecimal()

    @staticmethod
    def valid_email(email):
        return "@" in email and "." in email.split("@")[-1]

    def find_user(self):
        accountno = input("Enter the account number = ").strip().upper()
        pin = input("Enter the pin = ").strip()
        for user in Bank.data:
            if user["accountNo"] == accountno and user["pin"] == pin:
                return user
        print("No such user exists")
        return None

    @staticmethod
    def print_user(user):
        for key, value in user.items():
            if key != "pin":
                print(f"{key} : {value}")

    # ---------- bank operations ----------
    def CreateAccount(self):
        name = input("Enter the name = ").strip()
        age = Bank.input_number("Enter your age = ")
        phone = input("Enter the contact number = ").strip()
        email = input("Enter your email id = ").strip()
        pin = input("Enter a 4 digit pin = ").strip()

        if not (name and age >= 18 and Bank.valid_phone(phone)
                and Bank.valid_email(email) and Bank.valid_pin(pin)):
            print("Bank account cannot be created.")
            print("Need: a name, age 18+, 10 digit phone, valid email, 4 digit pin.")
            return

        info = {
            "name": name,
            "age": age,
            "Phone": phone,
            "email": email,
            "pin": pin,
            "accountNo": Bank.generate_account(),
            "balance": 0,
        }
        Bank.data.append(info)
        Bank.update()
        print("Bank account has been created successfully")
        Bank.print_user(info)
        print("Please note down your account number.")

    def DepositeMoney(self):
        user = self.find_user()
        if user is None:
            return
        amount = Bank.input_number("Enter amount to be deposited = ")
        if not 0 < amount <= 10000:
            print("Amount must be between 1 and 10000")
            return
        user["balance"] += amount
        Bank.update()
        print(f"Amount deposited successfully. Balance: {user['balance']}")

    def WithdrawMoney(self):
        user = self.find_user()
        if user is None:
            return
        amount = Bank.input_number("Enter amount to withdraw = ")
        if amount <= 0:
            print("Amount must be more than 0")
        elif amount > user["balance"]:
            print("Insufficient funds")
        else:
            user["balance"] -= amount
            Bank.update()
            print(f"Amount withdrawn successfully. Balance: {user['balance']}")

    def ShowDetails(self):
        user = self.find_user()
        if user is not None:
            Bank.print_user(user)

    def UpdateDetails(self):
        user = self.find_user()
        if user is None:
            return
        print("You cannot change your account number and balance")
        print("Leave a field empty if no change")

        name = input("Enter your new name : ").strip()
        age = input("Enter your new age : ").strip()
        email = input("Enter your updated email : ").strip()
        pin = input("Enter your new pin : ").strip()
        phone = input("Enter your new contact : ").strip()

        if ((age and not (age.isdecimal() and int(age) >= 18))
                or (email and not Bank.valid_email(email))
                or (pin and not Bank.valid_pin(pin))
                or (phone and not Bank.valid_phone(phone))):
            print("Invalid details. Nothing was changed.")
            return

        if name:
            user["name"] = name
        if age:
            user["age"] = int(age)
        if email:
            user["email"] = email
        if pin:
            user["pin"] = pin
        if phone:
            user["Phone"] = phone
        Bank.update()
        print("Details got updated successfully")

    def DeleteUser(self):
        user = self.find_user()
        if user is None:
            return
        check = input("Do you really want to delete your account (Y/N) ").strip().lower()
        if check == "y":
            Bank.data.remove(user)
            Bank.update()
            print("User account deleted successfully")
        else:
            print("Account not deleted")


def main():
    Bank.load_data()
    user = Bank()
    actions = {
        "1": user.CreateAccount,
        "2": user.DepositeMoney,
        "3": user.WithdrawMoney,
        "4": user.ShowDetails,
        "5": user.UpdateDetails,
        "6": user.DeleteUser,
    }

    while True:
        print("\n1. Create account\n2. Deposit\n3. Withdraw")
        print("4. Show details\n5. Update details\n6. Delete account\n0. Exit")
        choice = input("Enter your choice = ").strip()
        if choice == "0":
            print("Thank you!")
            break
        if choice in actions:
            actions[choice]()
        else:
            print("Invalid choice")


if __name__ == "__main__":
    main()
