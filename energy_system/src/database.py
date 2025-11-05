import sqlite3
import pandas as pd
from datetime import datetime
import os
from config import config

class DatabaseManager:
    def __init__(self, db_path=None):
        self.db_path = db_path or config.DATABASE_URL.replace('sqlite:///', '')
        self._ensure_directories()
        self._init_database()
    
    def _ensure_directories(self):
        """Создает необходимые папки"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(config.MODELS_DIR, exist_ok=True)
    
    def _init_database(self):
        """Инициализация структуры БД"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Таблица исторических данных
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS energy_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME UNIQUE NOT NULL,
                active_power REAL NOT NULL,
                reactive_power REAL,
                voltage REAL,
                temperature REAL,
                humidity REAL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица прогнозов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS energy_forecasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                forecast_timestamp DATETIME UNIQUE NOT NULL,
                predicted_power REAL NOT NULL,
                confidence_low REAL,
                confidence_high REAL,
                model_version TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица метрик моделей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS model_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name TEXT NOT NULL,
                r2_score REAL,
                mae_score REAL,
                rmse_score REAL,
                training_date DATETIME,
                features_used TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица системных логов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                module TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        
        self._log('INFO', 'Database initialized')
    
    def _get_connection(self):
        """Получение соединения с БД"""
        return sqlite3.connect(self.db_path)
    
    def _log(self, level, message, module='database'):
        """Логирование в БД"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO system_logs (level, message, module) VALUES (?, ?, ?)',
            (level, message, module)
        )
        conn.commit()
        conn.close()
    
    def save_energy_data(self, data_df):
        """Сохранение данных энергопотребления"""
        try:
            conn = self._get_connection()
            
            # Добавляем временную метку создания
            data_df = data_df.copy()
            if 'created_at' not in data_df.columns:
                data_df['created_at'] = datetime.now()
            
            # Сохраняем в БД
            data_df.to_sql('energy_history', conn, if_exists='append', index=False)
            conn.close()
            
            self._log('INFO', f'Saved {len(data_df)} energy records')
            return True
            
        except Exception as e:
            self._log('ERROR', f'Error saving energy data: {str(e)}')
            return False
    
    def get_energy_data(self, days=30, limit=None):
        """Получение исторических данных"""
        try:
            conn = self._get_connection()
            
            query = '''
                SELECT * FROM energy_history 
                WHERE timestamp >= datetime('now', ?)
                ORDER BY timestamp DESC
            '''
            
            if limit:
                query += f' LIMIT {limit}'
            
            df = pd.read_sql(query, conn, params=(f'-{days} days',))
            conn.close()
            
            # Конвертируем даты
            if 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
            if 'created_at' in df.columns:
                df['created_at'] = pd.to_datetime(df['created_at'])
            
            return df
            
        except Exception as e:
            self._log('ERROR', f'Error getting energy data: {str(e)}')
            return pd.DataFrame()
    
    def save_forecast(self, forecasts_df):
        """Сохранение прогнозов"""
        try:
            conn = self._get_connection()
            forecasts_df.to_sql('energy_forecasts', conn, if_exists='append', index=False)
            conn.close()
            
            self._log('INFO', f'Saved {len(forecasts_df)} forecast records')
            return True
            
        except Exception as e:
            self._log('ERROR', f'Error saving forecast: {str(e)}')
            return False
    
    def get_forecasts(self, hours=24):
        """Получение последних прогнозов"""
        try:
            conn = self._get_connection()
            
            query = '''
                SELECT * FROM energy_forecasts 
                WHERE forecast_timestamp >= datetime('now')
                ORDER BY forecast_timestamp ASC
                LIMIT ?
            '''
            
            df = pd.read_sql(query, conn, params=(hours,))
            conn.close()
            
            if 'forecast_timestamp' in df.columns:
                df['forecast_timestamp'] = pd.to_datetime(df['forecast_timestamp'])
            
            return df
            
        except Exception as e:
            self._log('ERROR', f'Error getting forecasts: {str(e)}')
            return pd.DataFrame()
    
    def save_model_metrics(self, metrics_dict):
        """Сохранение метрик модели"""
        try:
            conn = self._get_connection()
            
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO model_metrics 
                (model_name, r2_score, mae_score, rmse_score, training_date, features_used)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                metrics_dict.get('model_name'),
                metrics_dict.get('r2_score'),
                metrics_dict.get('mae_score'),
                metrics_dict.get('rmse_score'),
                metrics_dict.get('training_date'),
                metrics_dict.get('features_used')
            ))
            
            conn.commit()
            conn.close()
            
            self._log('INFO', 'Saved model metrics')
            return True
            
        except Exception as e:
            self._log('ERROR', f'Error saving model metrics: {str(e)}')
            return False
    
    def get_latest_metrics(self):
        """Получение последних метрик модели"""
        try:
            conn = self._get_connection()
            
            query = '''
                SELECT * FROM model_metrics 
                ORDER BY training_date DESC 
                LIMIT 1
            '''
            
            df = pd.read_sql(query, conn)
            conn.close()
            
            return df.iloc[0] if len(df) > 0 else None
            
        except Exception as e:
            self._log('ERROR', f'Error getting metrics: {str(e)}')
            return None
    
    def get_stats(self):
        """Получение статистики системы"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            stats = {}
            
            # Количество записей в истории
            cursor.execute('SELECT COUNT(*) FROM energy_history')
            stats['history_count'] = cursor.fetchone()[0]
            
            # Количество прогнозов
            cursor.execute('SELECT COUNT(*) FROM energy_forecasts')
            stats['forecast_count'] = cursor.fetchone()[0]
            
            # Последняя дата данных
            cursor.execute('SELECT MAX(timestamp) FROM energy_history')
            stats['last_data_date'] = cursor.fetchone()[0]
            
            # Количество метрик моделей
            cursor.execute('SELECT COUNT(*) FROM model_metrics')
            stats['models_count'] = cursor.fetchone()[0]
            
            conn.close()
            return stats
            
        except Exception as e:
            self._log('ERROR', f'Error getting stats: {str(e)}')
            return {}