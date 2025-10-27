from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import pandas as pd
import json

# Количество страниц для парсинга (можно менять)
PAGES_TO_PARSE = 56  # Поставьте нужное число: 5, 140 и т.д.

def login_to_miralinks(driver):
    """Авторизация на Miralinks"""
    print("Выполняем авторизацию...")
    
    # Переходим на страницу авторизации
    driver.get("https://miralinks.ru/login")
    time.sleep(3)
    
    # Сохраняем HTML для отладки
    with open('debug_login_page.html', 'w', encoding='utf-8') as f:
        f.write(driver.page_source)
    print("Сохранен HTML страницы авторизации")
    
    try:
        # Ждем пока страница полностью загрузится
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        
        # Используем JavaScript для ввода данных (обход проблемы с interactable)
        driver.execute_script("""
            // Находим поле логина и вводим данные
            var loginInput = document.querySelector('input[name="data[User][login]"]');
            if (loginInput) {
                loginInput.value = 'sssaniasofin';
                loginInput.dispatchEvent(new Event('input', { bubbles: true }));
            }
            
            // Находим поле пароля и вводим данные
            var passwordInput = document.querySelector('input[name="data[User][password]"]');
            if (passwordInput) {
                passwordInput.value = 'kYYFmnM.@8T.gpQ';
                passwordInput.dispatchEvent(new Event('input', { bubbles: true }));
            }
        """)
        
        print("Данные введены через JavaScript")
        time.sleep(2)
        
        # Нажимаем кнопку входа через JavaScript
        login_button = driver.find_element(By.CSS_SELECTOR, "a.login.js-submit")
        driver.execute_script("arguments[0].click();", login_button)
        print("Кнопка входа нажата")
        
        time.sleep(5)
        
        # Проверяем успешность авторизации
        current_url = driver.current_url
        print(f"Текущий URL после авторизации: {current_url}")
        
        if "login" not in current_url and "miralinks.ru" in current_url:
            print("✅ Авторизация успешна!")
            return True
        else:
            print("❌ Возможно ошибка авторизации")
            # Делаем скриншот для отладки
            driver.save_screenshot('login_debug.png')
            print("Скриншот сохранен как login_debug.png")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка авторизации: {e}")
        # Делаем скриншот для отладки
        driver.save_screenshot('login_error.png')
        print("Скриншот ошибки сохранен как login_error.png")
        return False

def go_to_catalog(driver):
    """Переход в каталог площадок"""
    print("Переходим в каталог площадок...")
    
    try:
        # Ищем ссылку на каталог по тексту
        catalog_link = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//span[contains(text(), 'Каталог площадок')]"))
        )
        
        # Кликаем через JavaScript для надежности
        driver.execute_script("arguments[0].click();", catalog_link)
        time.sleep(10)  # Ждем загрузки данных
        
        # Ждем появления блока с выбором количества строк
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.pages.nodisplayPhone"))
        )
        
        # Нажимаем на "50" для отображения 50 строк на странице
        try:
            fifty_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//div[@class='pages nodisplayPhone']/a[text()='50']"))
            )
            driver.execute_script("arguments[0].click();", fifty_button)
            print("✅ Установлено отображение 50 строк на странице")
            time.sleep(5)  # Ждем перезагрузки данных
        except Exception as e:
            print(f"❌ Не удалось нажать на '50': {e}")
            # Продолжаем работу, даже если не удалось изменить количество строк
        
        print("✅ Каталог загружен")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка перехода в каталог: {e}")
        return False

def parse_catalog_page(driver):
    """Парсим данные с текущей страницы каталога - ВСЕ столбцы"""
    print("Парсим данные со страницы...")
    
    data = []
    try:
        # Ждем загрузки таблицы
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "table.dataTable"))
        )
        
        # Сначала парсим заголовки
        headers = driver.execute_script("""
            var headers = [];
            var thElements = document.querySelectorAll('table.dataTable thead th:not(:first-child)');
            for (var i = 0; i < thElements.length; i++) {
                headers.push(thElements[i].textContent.trim().replace(/\\n\\t/g, '').replace(/\\s+/g, ' '));
            }
            return headers;
        """)
        
        print(f"Заголовки таблицы: {headers}")
        
        # Парсим данные строк
        page_data = driver.execute_script("""
            var data = [];
            var rows = document.querySelectorAll('table.dataTable tbody tr');
            
            for (var i = 0; i < rows.length; i++) {
                var rowData = {};
                var cells = rows[i].querySelectorAll('td');
                
                // Первая колонка - название и URL
                var nameElement = cells[0].querySelector('a');
                if (nameElement) {
                    rowData['Название_площадки'] = nameElement.textContent.trim();
                    rowData['URL_площадки'] = nameElement.href;
                }
                
                // Остальные колонки
                for (var j = 1; j < cells.length; j++) {
                    var header = arguments[0][j-1] || 'Column_' + j;
                    rowData[header] = cells[j].textContent.trim();
                }
                
                data.push(rowData);
            }
            return data;
        """, headers)
        
        print(f"Собрано {len(page_data)} записей со страницы")
        return page_data
                
    except Exception as e:
        print(f"Ошибка парсинга страницы: {e}")
        return []

def go_to_next_page(driver, page_number):
    """Переход на указанную страницу"""
    try:
        print(f"Переходим на страницу {page_number}...")
        
        # Ищем пагинацию через JavaScript
        pagination_found = driver.execute_script("""
            var links = document.querySelectorAll('.pagerElement a');
            for (var i = 0; i < links.length; i++) {
                if (links[i].textContent.trim() == arguments[0]) {
                    links[i].click();
                    return true;
                }
            }
            return false;
        """, str(page_number))
        
        if pagination_found:
            time.sleep(10)  # Ждем загрузки
            print(f"✅ Перешли на страницу {page_number}")
            return True
        else:
            print(f"❌ Страница {page_number} не найдена в пагинации")
            return False
        
    except Exception as e:
        print(f"Ошибка перехода на страницу {page_number}: {e}")
        return False

def parse_miralinks_catalog():
    # Настройки браузера
    options = Options()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    options.add_argument('--window-size=1920,1080')
    
    driver = webdriver.Chrome(options=options)
    all_data = []
    
    try:
        # Авторизация
        if not login_to_miralinks(driver):
            print("Проблемы с авторизацией, завершаем...")
            return
        
        # Переход в каталог
        if not go_to_catalog(driver):
            print("Не удалось перейти в каталог, завершаем...")
            return
        
        # Парсим первую страницу
        page_data = parse_catalog_page(driver)
        all_data.extend(page_data)
        print(f"Страница 1: собрано {len(page_data)} записей")
        
        # Парсим остальные страницы
        for page_num in range(2, PAGES_TO_PARSE + 1):
            if go_to_next_page(driver, page_num):
                page_data = parse_catalog_page(driver)
                all_data.extend(page_data)
                print(f"Страница {page_num}: собрано {len(page_data)} записей")
            else:
                print(f"Достигнут конец каталога на странице {page_num}")
                break
        
        # Сохраняем в Excel
        if all_data:
            df = pd.DataFrame(all_data)
            
            # Сохраняем ВСЕ данные как есть
            filename = f'miralinks_catalog_{PAGES_TO_PARSE}_pages.xlsx'
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Каталог площадок', index=False)
                
                # Автоподбор ширины колонок
                worksheet = writer.sheets['Каталог площадок']
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            
            print(f"✅ Все данные сохранены в {filename}")
            print(f"Всего собрано: {len(all_data)} записей")
            print(f"Колонки: {list(df.columns)}")
            
            # Автоматическая постобработка файла
            postprocess_excel_file(filename)
            
        else:
            print("❌ Не удалось собрать данные")
            
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        input("Нажмите Enter чтобы закрыть браузер...")
        driver.quit()
        print("Парсинг завершен")

def postprocess_excel_file(filename):
    """Автоматическая постобработка Excel файла - очистка URL"""
    print("🔧 Выполняем автоматическую постобработку файла...")
    
    try:
        from openpyxl import load_workbook
        import re
        
        # Открываем файл
        wb = load_workbook(filename)
        ws = wb['Каталог площадок']
        
        # Ищем столбец с URL
        url_column = None
        for col in range(1, ws.max_column + 1):
            cell_value = ws.cell(row=1, column=col).value
            if cell_value and 'URL' in str(cell_value):
                url_column = col
                print(f"Найден столбец URL: {cell_value} (колонка {url_column})")
                break
        
        if url_column:
            # Обрабатываем каждую ячейку в столбце URL
            processed_count = 0
            for row in range(2, ws.max_row + 1):
                cell = ws.cell(row=row, column=url_column)
                if cell.value:
                    original_value = str(cell.value)
                    
                    # Очистка URL - оставляем только домен (первую часть до пробела)
                    cleaned_value = original_value.split()[0] if original_value.strip() else ""
                    
                    # Дополнительная очистка от мусора
                    cleaned_value = re.sub(r'[\n\t\r]+', '', cleaned_value)
                    cleaned_value = cleaned_value.strip()
                    
                    if cleaned_value and cleaned_value != original_value:
                        cell.value = cleaned_value
                        processed_count += 1
            
            # Сохраняем изменения
            wb.save(filename)
            print(f"✅ Постобработка завершена! Обработано {processed_count} URL")
            
            # Создаем копию файла с пометкой "очищенный"
            clean_filename = filename.replace('.xlsx', '_cleaned.xlsx')
            wb.save(clean_filename)
            print(f"✅ Создана очищенная версия: {clean_filename}")
            
        else:
            print("❌ Столбец с URL не найден")
            
    except Exception as e:
        print(f"❌ Ошибка постобработки: {e}")
        import traceback
        traceback.print_exc()



if __name__ == "__main__":
    print(f"🚀 Запускаем парсинг {PAGES_TO_PARSE} страниц...")
    parse_miralinks_catalog()