ACCESS_TOKEN_TYPE = "access"

# Cookie-authenticated endpoints (refresh, logout) require this header. Browsers do not
# add custom headers to cross-site form posts, which blocks CSRF on top of SameSite=Strict.
CSRF_HEADER = "X-Requested-With"
CSRF_HEADER_VALUE = "fetch"
