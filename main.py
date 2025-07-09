from lib.bank.taiwan import TaiwanBank


def main():
    bank = TaiwanBank()
    print(bank.fetch_url())


if __name__ == "__main__":
    main()
