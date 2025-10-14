from app import db
from app.models.client import Client
from app.exceptions.client_exceptions import ClientNotFoundError


class ClientRepository:
    @staticmethod
    def create(agent_id, first_name, last_name, email, phone=None):
        client = Client(
            agent_id=agent_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone
        )
        db.session.add(client)
        db.session.commit()
        return client

    @staticmethod
    def get_by_id(client_id):
        client = Client.query.get(client_id)
        if not client:
            raise ClientNotFoundError(f"Client {client_id} not found")
        return client

    @staticmethod
    def get_by_agent_id(agent_id):
        return Client.query.filter_by(agent_id=agent_id).all()

    @staticmethod
    def update(client_id, **kwargs):
        client = ClientRepository.get_by_id(client_id)
        for key, value in kwargs.items():
            if hasattr(client, key):
                setattr(client, key, value)
        db.session.commit()
        return client

    @staticmethod
    def delete(client_id):
        client = ClientRepository.get_by_id(client_id)
        db.session.delete(client)
        db.session.commit()

    @staticmethod
    def update_verification_status(client_id, status):
        client = ClientRepository.get_by_id(client_id)
        client.verification_status = status
        db.session.commit()
        return client
