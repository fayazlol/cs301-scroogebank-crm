class User:
    def __init__(self, email, family_name=None, given_name=None, sub=None, preferred_username=None, group=None):
        self.email = email
        self.family_name = family_name
        self.given_name = given_name
        self.sub = sub  
        self.preferred_username = preferred_username
        self.group = group

    def to_dict(self):
        return {
            'email': self.email,
            'family_name': self.family_name,
            'given_name': self.given_name,
            'sub': self.sub,
            'preferred_username': self.preferred_username,
            'group': self.group
        }
    
    @classmethod
    def from_cognito_userinfo(cls, userinfo):
        """Create User instance from Cognito userinfo data"""
        groups = userinfo.get('cognito:groups', [])
        group = groups[0] if groups else None  
        
        return cls(
            email=userinfo.get('email'),
            family_name=userinfo.get('family_name'),
            given_name=userinfo.get('given_name'),
            sub=userinfo.get('sub'),
            preferred_username=userinfo.get('preferred_username'),
            group=group
        )
    
    @classmethod
    def from_session(cls, session_data):
        """Create User instance from session data"""
        return cls(
            email=session_data.get('email'),
            family_name=session_data.get('family_name'),
            given_name=session_data.get('given_name'),
            sub=session_data.get('sub'),
            preferred_username=session_data.get('preferred_username'),
            group=session_data.get('group')
        )
