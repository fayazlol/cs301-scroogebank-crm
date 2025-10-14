class User:
    def __init__(self, email, role):
        self.email = email
        self.role = role

    def to_dict(self):
        return {
            'email': self.email,
            'role': self.role
        }
