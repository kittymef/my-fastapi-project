import os
from pathlib import Path
from alembic import context
from sqlalchemy import create_engine

path = Path(os.environ.get("TODO_DATA_DIR", "data")) / "todo.db"
path.parent.mkdir(parents=True, exist_ok=True)
url = f"sqlite:///{path}"
if context.is_offline_mode():
    context.configure(url=url, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
