'''Module for managing an address book with contacts and phone numbers.'''

from collections import UserDict
from datetime import datetime, timedelta
import pickle
import dataclasses

# --- Decorator for error handling ---
def input_error(func):
    """Decorator for handling input errors in bot commands."""
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError:
            return "Give me name and phone please."
        except KeyError:
            return "Contact not found."
        except IndexError:
            return "Enter user name."
        except (TypeError, AttributeError) as e:
            return f"Error: {e}"
    return inner


@dataclasses.dataclass
class Field:
    """Base class for record fields."""
    value: str

    def __str__(self):
        return str(self.value)

@dataclasses.dataclass
class Name(Field):
    """Class for storing contact name. Required field."""

@dataclasses.dataclass
class Phone(Field):
    """Class for storing phone number. Validates format (10 digits)."""
    def __post_init__(self):
        if not self._validate(self.value):
            raise ValueError("Phone number must be 10 digits")

    @staticmethod
    def _validate(value: str) -> bool:
        return len(value) == 10 and value.isdigit()

@dataclasses.dataclass
class Birthday(Field):
    """Class for storing birthday. Validates format DD.MM.YYYY."""
    def __post_init__(self):
        try:
            datetime.strptime(self.value, "%d.%m.%Y")
        except ValueError as exc:
            raise ValueError("Invalid date format. Use DD.MM.YYYY") from exc

@dataclasses.dataclass
class Record:
    """Class for storing contact information, including name and list of phones."""
    name: Name
    phones: list = dataclasses.field(default_factory=list)
    birthday: Birthday = None

    def add_phone(self, phone_number: str):
        '''Add a new phone number to the contact.'''
        self.phones.append(Phone(phone_number))

    def remove_phone(self, phone_number: str):
        '''Remove a phone number from the contact.'''
        phone = self.find_phone(phone_number)
        if phone:
            self.phones.remove(phone)

    def edit_phone(self, old_number: str, new_number: str):
        '''Edit a phone number in the contact.'''
        phone = self.find_phone(old_number)
        if not phone:
            raise ValueError("Phone number not found")
    # Validation of the new number will occur when creating the Phone object
        self.phones[self.phones.index(phone)] = Phone(new_number)

    def find_phone(self, phone_number: str):
        '''Find a phone number in the contact.'''
        for phone in self.phones:
            if phone.value == phone_number:
                return phone
        return None

    def add_birthday(self, birthday: str):
        '''Add a birthday to the contact.'''
        self.birthday = Birthday(birthday)

    def __str__(self):
        phones = '; '.join(p.value for p in self.phones)
        birthday = f", birthday: {self.birthday.value}" if self.birthday else ""
        return f"Contact name: {self.name.value}, phones: {phones}{birthday}"

class AddressBook(UserDict):
    """Class for storing and managing records."""

    def add_record(self, record: Record):
        """Add a record to the address book."""
        self.data[record.name.value] = record

    def find(self, name: str):
        """Find a record by name."""
        return self.data.get(name)

    def delete(self, name: str):
        """Delete a record by name."""
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self):
        """Returns a list of dicts with names and greeting dates for the next 7 days."""
        upcoming_birthdays = []
        today = datetime.today().date()

        for record in self.data.values():
            if record.birthday:
                bday_date = datetime.strptime(record.birthday.value, "%d.%m.%Y").date()

                # Create the birthday date for this year
                bday_this_year = bday_date.replace(year=today.year)

                # If the birthday has already passed this year, check the next year
                if bday_this_year < today:
                    bday_this_year = bday_this_year.replace(year=today.year + 1)

                # Difference in days
                days_difference = (bday_this_year - today).days

                # Check if the birthday is within the next 7 days (including today)
                if 0 <= days_difference <= 7:
                    congratulation_date = bday_this_year

                    # If it falls on a weekend, move to Monday
                    if congratulation_date.weekday() == 5: # Saturday
                        congratulation_date += timedelta(days=2)
                    elif congratulation_date.weekday() == 6: # Sunday
                        congratulation_date += timedelta(days=1)

                    upcoming_birthdays.append({
                        "name": record.name.value,
                        "congratulation_date": congratulation_date.strftime("%d.%m.%Y")
                    })

        return upcoming_birthdays

# --- Bot Logic ---

def parse_input(user_input):
    '''Parse user input and return command and arguments.'''
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, args

@input_error
def add_contact(args, book: AddressBook):
    '''Add a new contact to the address book.'''
    if len(args) < 2:
        return "Error: Give me name and phone please."
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(Name(name))
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message

@input_error
def change_contact(args, book: AddressBook):
    '''Change the phone number of an existing contact.'''
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if record:
        record.edit_phone(old_phone, new_phone)
        return "Phone number updated."
    else:
        raise KeyError

@input_error
def show_phone(args, book: AddressBook):
    '''Show the phone number of a contact.'''
    name, *_ = args
    record = book.find(name)
    if record:
        return f"{name}'s phones: {'; '.join(p.value for p in record.phones)}"
    else:
        raise KeyError

@input_error
def show_all(book: AddressBook):
    '''Show all contacts in the address book.'''
    if not book.data:
        return "Address book is empty."
    return "\n".join(str(record) for record in book.data.values())

@input_error
def add_birthday(args, book: AddressBook):
    '''Add a birthday to a contact.'''
    name, birthday, *_ = args
    record = book.find(name)

    if record:
        record.add_birthday(birthday)
        return "Birthday added."
    else:
        raise KeyError

@input_error
def show_birthday(args, book: AddressBook):
    '''Show the birthday of a contact.'''
    name, *_ = args
    record = book.find(name)
    if record and record.birthday:
        return f"{name}'s birthday: {record.birthday.value}"
    elif record and not record.birthday:
        return f"{name} has no birthday set."
    else:
        raise KeyError

@input_error
def birthdays(_args: list, book: AddressBook):
    '''Show upcoming birthdays in the next 7 days.'''
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays."
    return "\n".join(f"{item['name']}: {item['congratulation_date']}" for item in upcoming)

def save_data(book, filename="addressbook.pkl"):
    '''
    Save AddressBook to a binary file.
    '''
    with open(filename, "wb") as f:
        pickle.dump(book, f)

def load_data(filename="addressbook.pkl"):
    '''
    Load AddressBook object from a file.
    If the file is not found, return a new empty AddressBook.
    '''
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        return AddressBook()

# --- Main Execution ---

def main():
    '''Main function to run the bot.'''
    book = load_data()
    print("Welcome to the assistant bot!")

    while True:
        try:
            user_input = input("Enter a command: ")
            if not user_input.strip():
                continue

            command, args = parse_input(user_input)

            if command in ["close", "exit"]:
                save_data(book)
                print("Good bye!")
                break

            elif command == "hello":
                print("How can I help you?")

            elif command == "add":
                print(add_contact(args, book))

            elif command == "change":
                print(change_contact(args, book))

            elif command == "phone":
                print(show_phone(args, book))

            elif command == "all":
                print(show_all(book))

            elif command == "add-birthday":
                print(add_birthday(args, book))

            elif command == "show-birthday":
                print(show_birthday(args, book))

            elif command == "birthdays":
                print(birthdays(args, book))

            else:
                print("Invalid command.")
        except KeyboardInterrupt:
            print("\nGood bye!")
            break

if __name__ == "__main__":
    main()
