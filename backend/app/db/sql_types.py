from sqlalchemy.types import TypeDecorator, String, JSON

class INETType(TypeDecorator):
    """Cross-dialect IP address type.

    - On PostgreSQL, uses native INET
    - On SQLite/others, stores as VARCHAR(45)
    """
    impl = String
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import INET as PG_INET
            return dialect.type_descriptor(PG_INET())
        return dialect.type_descriptor(String(45))


class StringArray(TypeDecorator):
    """Cross-dialect array of strings.

    - On PostgreSQL, uses ARRAY(String)
    - On SQLite/others, stores as JSON array
    """
    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import ARRAY as PG_ARRAY
            return dialect.type_descriptor(PG_ARRAY(String))
        return dialect.type_descriptor(JSON)


class JSONBType(TypeDecorator):
    """Cross-dialect JSONB type.

    - On PostgreSQL, uses native JSONB
    - On SQLite/others, uses JSON
    """
    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB
            return dialect.type_descriptor(PG_JSONB())
        return dialect.type_descriptor(JSON)
