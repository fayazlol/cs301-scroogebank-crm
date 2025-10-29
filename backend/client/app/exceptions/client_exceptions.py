class ClientNotFoundError(Exception):
    """Raised when a client is not found"""
    pass


class InvalidClientDataError(Exception):
    """Raised when client data is invalid"""
    pass


class DuplicateEmailError(Exception):
    """Raised when email already exists"""
    pass


class DuplicatePhoneError(Exception):
    """Raised when phone number already exists"""
    pass


class InvalidNameError(Exception):
    """Raised when name contains invalid characters"""
    pass


class InvalidDateOfBirthError(Exception):
    """Raised when date of birth is invalid or age is out of range"""
    pass


class InvalidPhoneFormatError(Exception):
    """Raised when phone number format is invalid"""
    pass


class InvalidPostalCodeError(Exception):
    """Raised when postal code format is invalid"""
    pass


class InvalidCountryError(Exception):
    """Raised when country is invalid"""
    pass


class InvalidGenderError(Exception):
    """Raised when gender value is invalid"""
    pass