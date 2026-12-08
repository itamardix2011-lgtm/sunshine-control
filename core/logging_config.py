"""
Configuración de logging estructurado para SUNSHINE CONTROL
"""
import logging
import sys
from typing import Any
from pythonjsonlogger import jsonlogger
from config import settings


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Formateador JSON personalizado con campos adicionales"""
    
    def add_fields(self, log_record: dict, record: logging.LogRecord, message_dict: dict):
        super().add_fields(log_record, record, message_dict)
        
        # Campos estándar
        log_record["timestamp"] = self.formatTime(record)
        log_record["level"] = record.levelname
        log_record["logger"] = record.name
        log_record["module"] = record.module
        log_record["function"] = record.funcName
        log_record["line"] = record.lineno
        
        # Contexto de aplicación
        log_record["app"] = "sunshine-control"
        log_record["version"] = settings.app_version
        log_record["environment"] = settings.environment
        
        # Extra fields from record
        for key, value in record.__dict__.items():
            if key not in {
                "name", "msg", "args", "created", "filename", "funcName",
                "levelname", "levelno", "lineno", "module", "msecs",
                "message", "name", "pathname", "process", "processName",
                "relativeCreated", "thread", "threadName", "exc_info",
                "exc_text", "stack_info", "timestamp"
            }:
                log_record[key] = value


def setup_logging() -> None:
    """Configura logging global de la aplicación"""
    
    # Limpiar handlers existentes
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    
    # Nivel de log
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    root_logger.setLevel(log_level)
    
    # Handler de consola
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    
    if settings.log_format == "json":
        # Formato JSON para producción/ELK/Datadog
        formatter = CustomJsonFormatter(
            "%(timestamp)s %(level)s %(name)s %(message)s"
        )
    else:
        # Formato legible para desarrollo
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)-30s | %(funcName)-20s:%(lineno)-4d | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
    
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # Configurar loggers de terceros
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.db_echo else logging.WARNING
    )
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)
    logging.getLogger("asyncpg").setLevel(logging.WARNING)
    
    # Log inicial
    logger = logging.getLogger(__name__)
    logger.info(
        "Logging configurado",
        extra={
            "log_level": settings.log_level,
            "log_format": settings.log_format,
        }
    )


def get_logger(name: str) -> logging.Logger:
    """Obtiene logger con nombre específico"""
    return logging.getLogger(name)


# Context manager para añadir contexto a logs
class LogContext:
    """Context manager para añadir campos extra a logs dentro de un bloque"""
    
    def __init__(self, logger: logging.Logger, **extra_fields):
        self.logger = logger
        self.extra_fields = extra_fields
        self.old_factory = None
    
    def __enter__(self):
        self.old_factory = logging.getLogRecordFactory()
        
        def record_factory(*args, **kwargs):
            record = self.old_factory(*args, **kwargs)
            for key, value in self.extra_fields.items():
                setattr(record, key, value)
            return record
        
        logging.setLogRecordFactory(record_factory)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        logging.setLogRecordFactory(self.old_factory)


# Helper para logging de auditoría
def log_audit(
    logger: logging.Logger,
    action: str,
    resource_type: str,
    resource_id: str | int,
    user_id: str | int,
    details: dict | None = None,
    success: bool = True
) -> None:
    """
    Registra evento de auditoría estructurado
    
    Args:
        logger: Logger a usar
        action: Acción realizada (CREATE, READ, UPDATE, DELETE, LOGIN, etc.)
        resource_type: Tipo de recurso (vehiculo, ingreso, contenedor, etc.)
        resource_id: ID del recurso afectado
        user_id: ID del usuario que realizó la acción
        details: Detalles adicionales
        success: Si la operación fue exitosa
    """
    logger.info(
        f"AUDIT: {action} {resource_type}",
        extra={
            "audit": True,
            "action": action,
            "resource_type": resource_type,
            "resource_id": str(resource_id),
            "user_id": str(user_id),
            "success": success,
            "details": details or {},
        }
    )