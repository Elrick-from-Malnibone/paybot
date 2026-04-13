import sqlite3
import secrets
import string
from loguru import logger
from config import DB_PATH

def init_db():
    """Инициализация БД с проверкой всех таблиц и колонок"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    logger.debug("Проверка структуры базы данных...")
    
    # ========== Таблица users ==========
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            subscribed BOOLEAN DEFAULT 0,
            banned BOOLEAN DEFAULT 0
        )
    ''')
    
    # Проверяем колонки в users
    c.execute("PRAGMA table_info(users)")
    columns = {col[1] for col in c.fetchall()}
    
    expected_columns = {'user_id', 'registered_at', 'subscribed', 'banned'}
    if columns != expected_columns:
        logger.warning(f"Колонки users не совпадают: {columns} vs {expected_columns}")
        
        if 'subscribed' not in columns:
            c.execute("ALTER TABLE users ADD COLUMN subscribed BOOLEAN DEFAULT 0")
            logger.info("Добавлена колонка subscribed")
        if 'banned' not in columns:
            c.execute("ALTER TABLE users ADD COLUMN banned BOOLEAN DEFAULT 0")
            logger.info("Добавлена колонка banned")
    
    # ========== Таблица products ==========
    c.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT,
            price INTEGER,
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    c.execute("PRAGMA table_info(products)")
    prod_columns = {col[1] for col in c.fetchall()}

    if 'content_type' not in prod_columns:
        c.execute("ALTER TABLE products ADD COLUMN content_type TEXT DEFAULT 'text'")
        logger.info("Добавлена колонка content_type в products")
    
    c.execute('''
    CREATE TABLE IF NOT EXISTS files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_id TEXT UNIQUE,
        file_name TEXT,
        mime_type TEXT,
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # ========== Таблица donate_buttons ==========
    c.execute('''
        CREATE TABLE IF NOT EXISTS donate_buttons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT,
            thank_you TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # ========== Таблица transactions ==========
    c.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_user INTEGER,
            to_user INTEGER,
            type TEXT,
            item_id INTEGER,
            amount INTEGER,
            telegram_payment_id TEXT,
            status TEXT DEFAULT 'paid',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    c.execute('''
    CREATE TABLE IF NOT EXISTS pending (
        user_id INTEGER PRIMARY KEY,
        product_id INTEGER,
        seller_id INTEGER,
        price INTEGER,
        content_type TEXT,
        content TEXT
    )
    ''')
    
    c.execute('''
    CREATE TABLE IF NOT EXISTS payment_links (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE,
        product_id INTEGER,
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    c.execute('''
    CREATE TABLE IF NOT EXISTS donate_links (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE,
        donate_id INTEGER,
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    conn.commit()
    conn.close()
    logger.success("✅ База данных готова")

def get_user(user_id):
    """Получить пользователя или создать если нет"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = c.fetchone()
    
    if not user:
        c.execute(
            "INSERT INTO users (user_id) VALUES (?)",
            (user_id,)
        )
        conn.commit()
        logger.info(f"🆕 Новый пользователь: {user_id}")
        user = (user_id, None, 0, 0)
    
    conn.close()
    return user

def get_user_by_id(user_id):
    """Просто получить данные пользователя"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    return user

def ban_user(user_id, admin_id):
    """Забанить пользователя (только для админа)"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET banned = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    logger.warning(f"Пользователь {user_id} забанен админом {admin_id}")

def unban_user(user_id, admin_id):
    """Разбанить пользователя"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET banned = 0 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    logger.info(f"Пользователь {user_id} разбанен админом {admin_id}")

def get_product(product_id):
    """Получить товар по ID"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    product = c.fetchone()
    conn.close()
    return product

def add_product(user_id, name, price, content_type, content):
    """Добавить новый товар"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO products (user_id, name, price, content_type, content) VALUES (?, ?, ?, ?, ?)",
        (user_id, name, price, content_type, content)
    )
    conn.commit()
    product_id = c.lastrowid
    conn.close()
    return product_id

def get_user_products(user_id):
    """Получить все товары пользователя"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT * FROM products WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,)
    )
    products = c.fetchall()
    conn.close()
    return products

def delete_product(product_id, user_id):
    """Удалить товар (с проверкой владельца)"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "DELETE FROM products WHERE id = ? AND user_id = ?",
        (product_id, user_id)
    )
    deleted = c.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

def save_file_info(file_id, file_name, mime_type, user_id):
    """Сохранить информацию о файле"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id FROM files WHERE file_id = ?", (file_id,))
    if c.fetchone():
        conn.close()
        return
    c.execute(
        "INSERT INTO files (file_id, file_name, mime_type, user_id) VALUES (?, ?, ?, ?)",
        (file_id, file_name, mime_type, user_id)
    )
    conn.commit()
    conn.close()

def save_pending(user_id, product_id, seller_id, price, content_type, content):
    """Сохранить информацию о начатом платеже"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM pending WHERE user_id = ?", (user_id,))
    c.execute(
        """INSERT INTO pending 
           (user_id, product_id, seller_id, price, content_type, content) 
           VALUES (?, ?, ?, ?, ?, ?)""",
        (user_id, product_id, seller_id, price, content_type, content)
    )
    conn.commit()
    conn.close()

def get_pending(user_id):
    """Получить информацию о pending платеже"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM pending WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    
    if row:
        return {
            'user_id': row[0],
            'product_id': row[1],
            'seller_id': row[2],
            'price': row[3],
            'content_type': row[4],
            'content': row[5]
        }
    return None

def delete_pending(user_id):
    """Удалить pending после успешного платежа"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM pending WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def save_transaction(from_user, to_user, type, item_id, amount, telegram_payment_id):
    """Сохранить транзакцию в БД"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """INSERT INTO transactions 
           (from_user, to_user, type, item_id, amount, telegram_payment_id) 
           VALUES (?, ?, ?, ?, ?, ?)""",
        (from_user, to_user, type, item_id, amount, telegram_payment_id)
    )
    conn.commit()
    conn.close()

def generate_unique_code(prefix='prod_', length=8):
    """Генерирует уникальный код для ссылки"""
    alphabet = string.ascii_letters + string.digits
    return prefix + ''.join(secrets.choice(alphabet) for _ in range(length))

def create_payment_link(product_id, user_id):
    """Создаёт уникальную ссылку для товара"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    while True:
        code = generate_unique_code('prod_')
        c.execute("SELECT id FROM payment_links WHERE code = ?", (code,))
        if not c.fetchone():
            break
    
    c.execute(
        "INSERT INTO payment_links (code, product_id, user_id) VALUES (?, ?, ?)",
        (code, product_id, user_id)
    )
    conn.commit()
    conn.close()
    return code

def get_product_by_code(code):
    """Получает товар по коду из ссылки"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute("SELECT product_id, user_id FROM payment_links WHERE code = ?", (code,))
    link = c.fetchone()
    
    if not link:
        conn.close()
        return None
    
    product_id, seller_id = link
    
    c.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    product = c.fetchone()
    conn.close()
    
    if product:
        return product + (seller_id,)
    return None

def save_donate_button(user_id, name, thank_you):
    """Сохранить или обновить донат-кнопку пользователя"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute("DELETE FROM donate_buttons WHERE user_id = ?", (user_id,))
    c.execute(
        "INSERT INTO donate_buttons (user_id, name, thank_you) VALUES (?, ?, ?)",
        (user_id, name, thank_you)
    )
    conn.commit()
    donate_id = c.lastrowid
    conn.close()
    return donate_id

def get_donate_button_by_id(donate_id):
    """Получить донат-кнопку по её ID"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM donate_buttons WHERE id = ?", (donate_id,))
    donate = c.fetchone()
    conn.close()
    return donate

def create_donate_link(donate_id, user_id):
    """Создаёт уникальную ссылку для доната"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    while True:
        code = generate_unique_code('donate_')
        c.execute("SELECT id FROM donate_links WHERE code = ?", (code,))
        if not c.fetchone():
            break
    
    c.execute(
        "INSERT INTO donate_links (code, donate_id, user_id) VALUES (?, ?, ?)",
        (code, donate_id, user_id)
    )
    conn.commit()
    conn.close()
    return code

def get_donate_by_code(code):
    """Получает донат-кнопку по коду из ссылки"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute("SELECT donate_id, user_id FROM donate_links WHERE code = ?", (code,))
    link = c.fetchone()
    
    if not link:
        conn.close()
        return None
    
    donate_id, seller_id = link
    
    c.execute("SELECT * FROM donate_buttons WHERE id = ?", (donate_id,))
    donate = c.fetchone()
    conn.close()
    
    if donate:
        return donate + (seller_id,)
    return None