def mask_email(email: str) -> str:
    return "***@" + email.partition("@")[2]
