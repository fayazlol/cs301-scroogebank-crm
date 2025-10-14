from app import db
from app.models.account import Account
from app.exceptions.account_exceptions import AccountNotFoundError


class AccountRepository:
    @staticmethod
    def create(client_id, account_number, account_type):
        account = Account(
            client_id=client_id,
            account_number=account_number,
            account_type=account_type
        )
        db.session.add(account)
        db.session.commit()
        return account

    @staticmethod
    def get_by_id(account_id):
        account = Account.query.get(account_id)
        if not account:
            raise AccountNotFoundError(f"Account {account_id} not found")
        return account

    @staticmethod
    def get_by_client_id(client_id):
        return Account.query.filter_by(client_id=client_id).all()

    @staticmethod
    def update(account_id, **kwargs):
        account = AccountRepository.get_by_id(account_id)
        for key, value in kwargs.items():
            if hasattr(account, key):
                setattr(account, key, value)
        db.session.commit()
        return account

    @staticmethod
    def delete(account_id):
        account = AccountRepository.get_by_id(account_id)
        db.session.delete(account)
        db.session.commit()

    @staticmethod
    def update_balance(account_id, amount):
        account = AccountRepository.get_by_id(account_id)
        account.balance += amount
        db.session.commit()
        return account
