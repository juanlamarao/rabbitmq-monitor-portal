"""Aguarda o MySQL e aplica o upgrade compatível antes de iniciar os processos."""
import logging
import time
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from app.core.config import settings
from app.core.database import engine
from app.core.schema_upgrade import upgrade_schema

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    logger.info(
        "Verificando schema MySQL: host=%s porta=%s banco=%s usuario=%s",
        settings.mysql_host,
        settings.mysql_port,
        settings.mysql_database,
        settings.mysql_user,
    )
    for attempt in range(1, 61):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1 FROM monitor_templates LIMIT 1"))
        except Exception as exc:
            # Mostra classe do erro e código MySQL, sem registrar usuário/senha/DSN.
            mysql_code = None
            if isinstance(exc, DBAPIError) and getattr(exc.orig, "args", None):
                mysql_code = exc.orig.args[0]
            logger.warning(
                "Aguardando schema MySQL (tentativa %s/60): erro=%s mysql_code=%s",
                attempt,
                type(exc).__name__,
                mysql_code,
            )
            if attempt == 60:
                raise
            time.sleep(5)
            continue
        upgrade_schema(engine)
        logger.info("Schema MySQL compatível.")
        return


if __name__ == "__main__":
    main()
