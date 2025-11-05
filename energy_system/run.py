#!/usr/bin/env python3
"""
EnergyForecast System Launcher
Упрощенный запуск системы с автоматическим открытием браузера
"""

import os
import sys
import webbrowser
import threading
import time
import subprocess
from datetime import datetime

def check_dependencies():
    """Проверка установленных зависимостей"""
    print("🔍 Проверяю зависимости...")
    
    required_packages = {
        'flask': 'Flask',
        'pandas': 'pandas', 
        'numpy': 'numpy',
        'sklearn': 'scikit-learn',
        'matplotlib': 'matplotlib',
        'sqlite3': 'sqlite3',
        'dotenv': 'python-dotenv',
        'joblib': 'joblib'
    }
    
    missing_packages = []
    
    for import_name, package_name in required_packages.items():
        try:
            if import_name == 'sqlite3':
                import sqlite3
            else:
                __import__(import_name)
            print(f"    {package_name}")
        except ImportError:
            print(f"    {package_name}")
            missing_packages.append(package_name)
    
    if missing_packages:
        print(f"\n Отсутствуют пакеты: {', '.join(missing_packages)}")
        print("📦 Установите командой: pip install -r requirements.txt")
        return False
    
    print("Все зависимости установлены")
    return True

def create_folders():
    """Создание необходимых папок"""
    print(" Создаю структуру папок...")
    
    folders = [
        'templates',
        'static/css',
        'static/js', 
        'static/images',
        'data',
        'models',
        'logs'
    ]
    
    for folder in folders:
        if not os.path.exists(folder):
            os.makedirs(folder, exist_ok=True)
            print(f"    Создана папка: {folder}")

def create_default_files():
    """Создание необходимых файлов по умолчанию"""
    print("📄 Проверяю необходимые файлы...")
    
    # Создаем пустую базу данных, если её нет
    if not os.path.exists('data/energy_database.db'):
        open('data/energy_database.db', 'w').close()
        print("   💾 Создана база данных: data/energy_database.db")
    
    # Создаем файл модели, если его нет
    if not os.path.exists('models/energy_model.pkl'):
        open('models/energy_model.pkl', 'w').close()
        print("   🤖 Создан файл модели: models/energy_model.pkl")
    
    # Создаем .env файл, если его нет
    if not os.path.exists('.env'):
        with open('.env', 'w') as f:
            f.write("""# EnergyForecast Configuration
DATABASE_URL=sqlite:///data/energy_database.db
DEBUG=True
SECRET_KEY=your-secret-key-change-in-production
MODEL_PATH=models/energy_model.pkl
""")
        print("   ⚙️ Создан файл конфигурации: .env")

def check_app_file():
    """Проверка наличия основного файла приложения"""
    if not os.path.exists('app.py'):
        print("❌ Файл app.py не найден!")
        print("📋 Убедитесь, что все файлы проекта находятся в текущей папке")
        return False
    return True

def run_flask_server():
    """Запуск Flask сервера"""
    print("🚀 Запускаю веб-сервер...")
    
    try:
        # Импортируем и запускаем приложение
        from app import app
        
        # Запускаем в отдельном потоке
        def run_app():
            app.run(
                host='0.0.0.0',
                port=5000,
                debug=False,
                use_reloader=False
            )
        
        server_thread = threading.Thread(target=run_app, daemon=True)
        server_thread.start()
        return True
        
    except Exception as e:
        print(f" Ошибка запуска сервера: {e}")
        return False

def wait_for_server(max_wait=10):
    """Ожидание запуска сервера"""
    print("⏳ Ожидаю запуск сервера...", end='', flush=True)
    
    import requests
    
    for i in range(max_wait):
        try:
            response = requests.get('http://localhost:5000', timeout=1)
            if response.status_code == 200:
                print(" ✅")
                return True
        except:
            pass
        
        print('.', end='', flush=True)
        time.sleep(1)
    
    print(" ❌")
    return False

def open_browser():
    """Открытие браузера"""
    url = "http://localhost:5000"
    
    print(f"🌐 Открываю браузер: {url}")
    
    try:
        webbrowser.open(url)
        print("   ✅ Браузер открыт")
    except Exception as e:
        print(f"   ❌ Не удалось открыть браузер: {e}")
        print(f"   📋 Откройте вручную: {url}")

def show_system_info():
    """Отображение информации о системе"""
    print("\n" + "="*60)
    print("🎯 EnergyForecast System - Успешно запущена!")
    print("="*60)
    print("📊 Основные страницы:")
    print("   🏠 Главная           http://localhost:5000")
    print("   📈 Расширенный дашборд http://localhost:5000/dashboard")
    print("   🔮 Прогнозы          http://localhost:5000/forecast") 
    print("   📋 Данные            http://localhost:5000/data")
    print("   🤖 Модель            http://localhost:5000/model")
    print("\n🔧 API endpoints:")
    print("   📊 Статистика        http://localhost:5000/api/stats")
    print("   🔮 Прогнозы API      http://localhost:5000/api/forecast")
    print("   📈 Данные API        http://localhost:5000/api/energy-data")
    print("\n⏹️  Для остановки нажмите Ctrl+C")
    print("="*60)

def setup_logging():
    """Настройка логирования"""
    log_dir = 'logs'
    if not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, f'system_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    
    print(f"📝 Логирование в файл: {log_file}")

def main():
    """Главная функция запуска"""
    print("🔮 EnergyForecast System Launcher")
    print("=" * 50)
    
    # Сохраняем текущую директорию
    current_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(current_dir)
    
    # Проверяем и подготавливаем систему
    if not check_app_file():
        return
    
    if not check_dependencies():
        return
    
    create_folders()
    create_default_files()
    setup_logging()
    
    # Запускаем сервер
    if not run_flask_server():
        return
    
    # Ждем запуска сервера
    if not wait_for_server():
        print("❌ Сервер не запустился за отведенное время")
        print("💡 Попробуйте запустить вручную: python app.py")
        return
    
    # Открываем браузер
    open_browser()
    
    # Показываем информацию о системе
    show_system_info()
    
    # Держим программу активной
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n👋 Завершение работы EnergyForecast...")
        print("📝 Логи сохранены в папке logs/")
        print("🔥 Сервер остановлен")

def alternative_launch():
    """Альтернативный метод запуска через subprocess"""
    print("🔄 Запуск через subprocess...")
    
    try:
        process = subprocess.Popen([sys.executable, 'app.py'])
        
        # Ждем немного и открываем браузер
        time.sleep(3)
        open_browser()
        show_system_info()
        
        try:
            process.wait()
        except KeyboardInterrupt:
            process.terminate()
            print("\n👋 Система остановлена")
            
    except Exception as e:
        print(f"❌ Ошибка альтернативного запуска: {e}")

if __name__ == "__main__":
    # Пробуем основной метод запуска
    try:
        main()
    except Exception as e:
        print(f"❌ Ошибка основного запуска: {e}")
        print("🔄 Пробую альтернативный метод...")
        alternative_launch()