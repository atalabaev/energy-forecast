import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # База данных
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///data/energy_database.db')
    
    # ML модель
    MODEL_PATH = os.getenv('MODEL_PATH', 'models/energy_model.pkl')
    
    # Настройки приложения
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    
    # Настройки данных
    DEFAULT_FORECAST_HORIZON = 24
    DATA_DAYS = 90
    
    # Пути
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    MODELS_DIR = os.path.join(BASE_DIR, 'models')
    TEMPLATES_DIR = os.path.join(BASE_DIR, 'templates')
    STATIC_DIR = os.path.join(BASE_DIR, 'static')

config = Config()