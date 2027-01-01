from enum import StrEnum


class Origin(StrEnum):
    CONFIG = "trusted_config"
    MODEL = "untrusted_model"
    MAIL = "untrusted_mail"
    RESULT = "untrusted_result"
