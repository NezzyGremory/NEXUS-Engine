import logging

import pytest

from engine.core import logger as nexus_logger


@pytest.fixture(autouse=True)
def _clean_logging():
    yield
    nexus_logger.reset_logging()


def test_get_logger_namespaces_names():
    assert nexus_logger.get_logger().name == "nexus"
    assert nexus_logger.get_logger("graphics").name == "nexus.graphics"
    assert nexus_logger.get_logger("nexus.physics").name == "nexus.physics"


def test_configure_logging_writes_to_file(tmp_path):
    log_file = tmp_path / "sub" / "engine.log"
    nexus_logger.configure_logging(level="DEBUG", log_file=log_file, console=False)
    nexus_logger.get_logger("test").debug("hello file")
    nexus_logger.reset_logging()
    content = log_file.read_text(encoding="utf-8")
    assert "hello file" in content
    assert "nexus.test" in content


def test_configure_logging_is_idempotent():
    nexus_logger.configure_logging(console=True)
    nexus_logger.configure_logging(console=True)
    owned = [
        h for h in nexus_logger.get_logger().handlers if h in nexus_logger._configured_handlers
    ]
    assert len(owned) == 1


def test_custom_handler_receives_records():
    records: list[logging.LogRecord] = []

    class Collect(logging.Handler):
        def emit(self, record):
            records.append(record)

    nexus_logger.configure_logging(console=False)
    nexus_logger.add_handler(Collect())
    nexus_logger.get_logger("editor").warning("console line")
    assert [r.getMessage() for r in records] == ["console line"]
