"""Запуск работ только через локальный изолированный обработчик."""
from ml_service.isolated_runner import (
    check_code_safety, run_cpp_code, run_java_code, run_javascript_code, run_python_code,
)

__all__ = ["check_code_safety", "run_cpp_code", "run_java_code",
           "run_javascript_code", "run_python_code"]
