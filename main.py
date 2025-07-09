from lib.bank.taiwan import TaiwanBank


def main():
    bank = TaiwanBank()
    for currency in bank.currencies:
        print(currency)


if __name__ == "__main__":
    main()
