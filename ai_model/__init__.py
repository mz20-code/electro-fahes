"""
ai_model/__init__.py
Inverter Error Detection AI Module
"""

from .model import (
    InverterErrorDetectionModel,
    get_model,
    predict_error_from_image
)

from .utils import (
    load_image,
    enhance_image_quality,
    preprocess_image_for_detection,
    extract_error_code_multi_engine,
    validate_error_code,
    normalize_error_code
)

__version__ = '1.0.0'
__author__ = 'Electro Fahes Team'

__all__ = [
    'InverterErrorDetectionModel',
    'get_model',
    'predict_error_from_image',
    'load_image',
    'enhance_image_quality',
    'preprocess_image_for_detection',
    'extract_error_code_multi_engine',
    'validate_error_code',
    'normalize_error_code',
]