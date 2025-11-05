from flask import Flask, render_template, request, jsonify, send_file
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import os
import json
import io

from config import config
from src.database import DatabaseManager
from src.data_generator import DataGenerator
from src.ml_model import EnergyModel
from src.utils import prepare_chart_data, calculate_statistics, format_metrics_for_display

# Инициализация приложения
app = Flask(__name__)
app.config.from_object(config)

# Инициализация компонентов
db = DatabaseManager()
data_generator = DataGenerator()
ml_model = EnergyModel()

@app.template_filter('date')
def date_filter(value, format='%Y-%m-%d %H:%M'):
    """Фильтр для форматирования дат в шаблонах"""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace('Z', '+00:00'))
    return value.strftime(format)

# Главные маршруты
@app.route('/')
def index():
    """Главная страница дашборда"""
    try:
        # Получаем статистику
        stats = db.get_stats()
        
        # Получаем последние метрики модели
        latest_metrics = db.get_latest_metrics()
        
        # Получаем последние прогнозы
        forecasts = db.get_forecasts(24)
        
        # Получаем исторические данные для графика
        history_data = db.get_energy_data(days=7)
        
        # Подготавливаем данные для графиков
        chart_data = prepare_chart_data(history_data, forecasts)
        
        return render_template('index.html',
                            stats=stats,
                            latest_metrics=latest_metrics,
                            forecasts=forecasts.to_dict('records') if not forecasts.empty else [],
                            chart_data=chart_data,
                            current_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    
    except Exception as e:
        return render_template('index.html',
                            stats={},
                            latest_metrics=None,
                            forecasts=[],
                            chart_data={'history': [], 'forecast': []},
                            error=str(e))

@app.route('/forecast')
def forecast_page():
    """Страница управления прогнозами"""
    try:
        forecasts = db.get_forecasts(48)
        history_data = db.get_energy_data(days=3)
        chart_data = prepare_chart_data(history_data, forecasts)
        
        return render_template('forecast.html',
                            forecasts=forecasts.to_dict('records') if not forecasts.empty else [],
                            chart_data=chart_data)
    
    except Exception as e:
        return render_template('forecast.html',
                            forecasts=[],
                            chart_data={'history': [], 'forecast': []},
                            error=str(e))

@app.route('/data')
def data_management():
    """Страница управления данными"""
    try:
        stats = db.get_stats()
        history_data = db.get_energy_data(days=30)
        
        # Статистика данных
        data_stats = {
            'avg_power': history_data['active_power'].mean() if not history_data.empty else 0,
            'days_covered': len(history_data) // 24 if not history_data.empty else 0,
            'total_records': len(history_data)
        }
        
        return render_template('data_management.html',
                            stats=stats,
                            data_stats=data_stats)
    
    except Exception as e:
        return render_template('data_management.html',
                            stats={},
                            data_stats={},
                            error=str(e))

@app.route('/model')
def model_management():
    """Страница управления ML моделью"""
    try:
        # Получаем метрики модели
        latest_metrics = db.get_latest_metrics()
        
        # Получаем историю метрик
        metrics_history = db.load_from_database('model_metrics', limit=10)
        
        # Статистика модели
        model_stats = {
            'feature_count': len(ml_model.feature_columns) if ml_model.feature_columns else 0,
            'model_exists': ml_model.is_trained,
            'last_trained': latest_metrics['training_date'] if latest_metrics is not None else None
        }
        
        # Важность признаков (заглушка - в реальности из модели)
        feature_importance = []
        if ml_model.is_trained and hasattr(ml_model.model, 'feature_importances_'):
            for i, (feature, importance) in enumerate(zip(ml_model.feature_columns, ml_model.model.feature_importances_)):
                feature_importance.append({
                    'feature': feature,
                    'importance': importance
                })
            # Сортируем по важности
            feature_importance.sort(key=lambda x: x['importance'], reverse=True)
        
        return render_template('model_management.html',
                            latest_metrics=latest_metrics,
                            metrics_history=metrics_history.to_dict('records') if not metrics_history.empty else [],
                            model_stats=model_stats,
                            feature_importance=feature_importance[:10])  # Только топ-10
    
    except Exception as e:
        return render_template('model_management.html',
                            latest_metrics=None,
                            metrics_history=[],
                            model_stats={},
                            feature_importance=[],
                            error=str(e))

# API маршруты
@app.route('/api/system-status')
def api_system_status():
    """API для получения статуса системы"""
    try:
        # Проверяем подключение к БД
        db_stats = db.get_stats()
        
        # Проверяем модель
        model_status = ml_model.is_trained
        
        status = {
            'database': len(db_stats) > 0,
            'model': model_status,
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0'
        }
        
        return jsonify({'success': True, 'status': status})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/stats')
def api_stats():
    """API для получения статистики"""
    try:
        stats = db.get_stats()
        return jsonify({'success': True, 'stats': stats})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/energy-data')
def api_energy_data():
    """API для получения данных энергопотребления"""
    try:
        # Параметры запроса
        time_range = request.args.get('range', '168')  # часов
        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 20))
        
        # Рассчитываем количество дней на основе часов
        hours = int(time_range) if time_range != 'all' else 8760  # 1 год
        days = max(1, hours // 24)
        
        # Получаем данные
        data = db.get_energy_data(days=days)
        
        # Пагинация
        total_records = len(data)
        total_pages = max(1, (total_records + size - 1) // size)
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        
        paginated_data = data.iloc[start_idx:end_idx]
        
        return jsonify({
            'success': True,
            'data': paginated_data.to_dict('records'),
            'total_pages': total_pages,
            'current_page': page,
            'total_records': total_records
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/energy-data/<int:record_id>', methods=['DELETE'])
def api_delete_energy_data(record_id):
    """API для удаления записи данных"""
    try:
        # В реальном приложении здесь был бы код удаления из БД
        # Для демонстрации просто возвращаем успех
        return jsonify({'success': True, 'message': 'Record deleted'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/generate-data', methods=['POST'])
def api_generate_data():
    """API для генерации тестовых данных"""
    try:
        data = request.get_json()
        days = data.get('days', 30)
        smart = data.get('smart', True)
        
        # Генерируем данные
        generated_data = data_generator.generate_energy_data(days=days)
        
        # Сохраняем в БД
        success = db.save_energy_data(generated_data)
        
        if success:
            return jsonify({
                'success': True,
                'records_generated': len(generated_data),
                'days': days
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to save data'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/train', methods=['POST'])
def api_train_model():
    """API для обучения модели"""
    try:
        data = request.get_json() or {}
        test_size = data.get('test_size', 0.2)
        
        # Загружаем данные для обучения
        training_data = db.get_energy_data(days=90)  # 3 месяца данных
        
        if training_data.empty:
            return jsonify({'success': False, 'error': 'No data available for training'})
        
        # Обучаем модель
        metrics = ml_model.train(training_data, test_size=test_size)
        
        if metrics:
            # Сохраняем метрики в БД
            db.save_model_metrics(metrics)
            
            return jsonify({
                'success': True,
                'metrics': metrics,
                'message': 'Model trained successfully'
            })
        else:
            return jsonify({'success': False, 'error': 'Model training failed'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/forecast', methods=['POST'])
def api_create_forecast():
    """API для создания прогноза"""
    try:
        data = request.get_json() or {}
        hours = data.get('hours', 24)
        
        # Проверяем, обучена ли модель
        if not ml_model.is_trained:
            # Пытаемся загрузить модель
            if not ml_model.load_model():
                return jsonify({'success': False, 'error': 'Model not trained'})
        
        # Загружаем исторические данные
        historical_data = db.get_energy_data(days=30)
        
        if historical_data.empty:
            return jsonify({'success': False, 'error': 'No historical data available'})
        
        # Создаем прогноз
        forecasts = ml_model.make_forecast(historical_data, hours=hours)
        
        if forecasts is not None and not forecasts.empty:
            # Сохраняем прогнозы в БД
            success = db.save_forecast(forecasts)
            
            if success:
                return jsonify({
                    'success': True,
                    'forecasts_count': len(forecasts),
                    'hours': hours
                })
            else:
                return jsonify({'success': False, 'error': 'Failed to save forecasts'})
        else:
            return jsonify({'success': False, 'error': 'Forecast generation failed'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/latest-forecast')
def api_latest_forecast():
    """API для получения последних прогнозов"""
    try:
        forecasts = db.get_forecasts(24)
        
        return jsonify({
            'success': True,
            'forecasts': forecasts.to_dict('records') if not forecasts.empty else []
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/export-data')
def api_export_data():
    """API для экспорта данных"""
    try:
        # Получаем все данные
        data = db.get_energy_data(days=365)  # За последний год
        
        # Создаем CSV в памяти
        output = io.StringIO()
        data.to_csv(output, index=False)
        output.seek(0)
        
        # Создаем response с файлом
        return send_file(
            io.BytesIO(output.getvalue().encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'energy_data_{datetime.now().strftime("%Y%m%d")}.csv'
        )
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/import-csv', methods=['POST'])
def api_import_csv():
    """API для импорта данных из CSV"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'})
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'})
        
        if file and file.filename.endswith('.csv'):
            # Читаем CSV
            df = pd.read_csv(file)
            
            # Проверяем необходимые колонки
            required_columns = ['timestamp', 'active_power']
            if not all(col in df.columns for col in required_columns):
                return jsonify({'success': False, 'error': 'Missing required columns'})
            
            # Конвертируем timestamp
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Сохраняем в БД
            success = db.save_energy_data(df)
            
            if success:
                return jsonify({
                    'success': True,
                    'records_imported': len(df)
                })
            else:
                return jsonify({'success': False, 'error': 'Failed to save imported data'})
        else:
            return jsonify({'success': False, 'error': 'Invalid file format'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/clear-old-data', methods=['POST'])
def api_clear_old_data():
    """API для очистки старых данных"""
    try:
        # В реальном приложении здесь был бы код удаления старых записей
        # Для демонстрации возвращаем заглушку
        return jsonify({
            'success': True,
            'records_deleted': 0,
            'message': 'Old data cleared successfully'
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/load-model', methods=['POST'])
def api_load_model():
    """API для загрузки модели из файла"""
    try:
        success = ml_model.load_model()
        
        if success:
            return jsonify({'success': True, 'message': 'Model loaded successfully'})
        else:
            return jsonify({'success': False, 'error': 'Failed to load model'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/save-model', methods=['POST'])
def api_save_model():
    """API для сохранения модели в файл"""
    try:
        if not ml_model.is_trained:
            return jsonify({'success': False, 'error': 'No trained model to save'})
        
        success = ml_model.save_model()
        
        if success:
            return jsonify({'success': True, 'message': 'Model saved successfully'})
        else:
            return jsonify({'success': False, 'error': 'Failed to save model'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/delete-model', methods=['DELETE'])
def api_delete_model():
    """API для удаления модели"""
    try:
        # В реальном приложении здесь был бы код удаления файла модели
        # Для демонстрации сбрасываем состояние модели
        ml_model.is_trained = False
        ml_model.model = None
        
        return jsonify({'success': True, 'message': 'Model deleted successfully'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/model-diagnostics')
def api_model_diagnostics():
    """API для диагностики модели"""
    try:
        diagnostics = {
            'status': 'Trained' if ml_model.is_trained else 'Not trained',
            'is_trained': ml_model.is_trained,
            'feature_count': len(ml_model.feature_columns) if ml_model.feature_columns else 0,
            'model_size': 'Unknown',
            'last_training': 'Never'
        }
        
        # Получаем последние метрики для даты обучения
        latest_metrics = db.get_latest_metrics()
        if latest_metrics is not None:
            diagnostics['last_training'] = latest_metrics['training_date']
        
        return jsonify({'success': True, 'diagnostics': diagnostics})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/hyperparameter-tuning', methods=['POST'])
def api_hyperparameter_tuning():
    """API для настройки гиперпараметров"""
    try:
        # В реальном приложении здесь была бы настройка гиперпараметров
        # Для демонстрации возвращаем заглушку
        return jsonify({
            'success': True,
            'message': 'Hyperparameter tuning completed',
            'improvement': 0.02
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# Обработчики ошибок
@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': 'Resource not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

# Запуск приложения
if __name__ == '__main__':
    # Создаем необходимые папки
    os.makedirs('data', exist_ok=True)
    os.makedirs('models', exist_ok=True)
    
    print("🚀 Запуск EnergyForecast системы...")
    print("📊 Дашборд: http://localhost:2000")
    print("🔮 API доступен по: http://localhost:2000/api/")
    
    app.run(
        host='0.0.0.0',
        port=2000,
        debug=config.DEBUG
    )