"""
Constants for authentication module.
"""

# Token settings
TOKEN_TYPE = "Bearer"
TOKEN_EXPIRE_HOURS = 24
CANVAS_TOKEN_EXPIRE_HOURS = 1

# OAuth state
OAUTH_STATE_LENGTH = 32
# Short-lived, HttpOnly cookie that binds the OAuth `state` to the browser that
# started the login, so the callback can reject login CSRF.
OAUTH_STATE_COOKIE = "canvas_oauth_state"
OAUTH_STATE_COOKIE_MAX_AGE = 600  # seconds
OAUTH_STATE_COOKIE_PATH = "/auth"

# Error messages
ERROR_INVALID_CREDENTIALS = "Invalid credentials"
ERROR_USER_NOT_FOUND = "User not found"
ERROR_TOKEN_EXPIRED = "Token has expired"
ERROR_TOKEN_REFRESH_FAILED = "Token refresh failed - please login again"
