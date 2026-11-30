def boolean(valor):
    if valor in ("true", "false"):
        return "BOOL_LITERAL"
    return None
