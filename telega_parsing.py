import asyncio
import csv
from datetime import datetime, timedelta, timezone
from telethon import TelegramClient
from telethon.errors import FloodWaitError
import os
from dotenv import load_dotenv
load_dotenv()


# подгружаем данные для авторизации
api_id   = os.getenv("api_id")
api_hash = os.getenv("api_hash")
phone    = os.getenv("phone")

# список каналов для парсинга
CHANNELS = [
    'rian_ru',
    'mash'
]

# Настройки сбора данных
DAYS_BACK   = 50  # количество дней
OUTPUT_FILE = 'telegram_posts.csv'

# ----- можно настроить дату, с которой начнется парсинг ---- #
# last_processed_date = datetime(2025, 5, 17, tzinfo=timezone.utc)

client = TelegramClient('seccion_name', 
                        api_id = api_id,
                        api_hash = api_hash,
                        lang_code = 'ru',
                        system_lang_code = 'ru-RU')

def init_csv():
    """Инициализация CSV-файла с заголовками"""
    if not os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f, delimiter=';')
            writer.writerow(['date', 'text', 'views', 'reposts', 'channel'])

async def scrape_channel(channel_username, cutoff_date):
    """Сбор постов из одного канала"""
    posts_count = 0
    try:
        entity = await client.get_entity(channel_username)
        print(f"Канал найден: {entity.title} (@{channel_username})")
    except ValueError:
        print(f"Канал @{channel_username} не найден!")
        return posts_count
    
    # открытие файла в режиме дозаписи
    with open(OUTPUT_FILE, 'a', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=';')

        # async for message in client.iter_messages(entity, offset_date=last_processed_date, limit=None):
        async for message in client.iter_messages(entity, offset_date=None, limit = 100): # спарсим только 100 постов с каждого канала 
            
            # Прерываем, если сообщение старше целевой даты
            if message.date and message.date < cutoff_date:
                print(f"Достигнут лимит даты ({cutoff_date.date()}), остановка.")
                break

            if message.text and len(message.text.strip()) > 0:

                views = message.views if message.views is not None else 0
                reposts = message.forwards if message.forwards is not None else 0
                clean_text = message.text.replace('\n', ' ').replace('\r', ' ').strip()

                writer.writerow([
                    message.date.strftime('%Y-%m-%d %H:%M:%S'),
                    clean_text,
                    views,
                    reposts,
                    channel_username
                ])
                posts_count += 1
                
                # Прогресс каждые 50 постов
                if posts_count % 50 == 0:
                    print(f"Сохранено {posts_count} постов из @{channel_username}...")
                await asyncio.sleep(0.1)
    
    return posts_count


async def main():
    await client.start(phone=phone)
    print(f"Авторизация успешна")

    # Рассчитываем дату отсечения
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=DAYS_BACK)
    print(f"Сбор данных за период: {cutoff_date.date()} — {datetime.now().date()}")   


    init_csv()

    total_posts = 0
    
    for channel in CHANNELS:
        print(f"\nОбработка канала: @{channel}")
        try:
            posts = await scrape_channel(channel, cutoff_date)
            total_posts += posts
            print(f"Из @{channel} собрано {posts} постов")
            await asyncio.sleep(2)
            
        except FloodWaitError as e:
            print(f"Превышен лимит запросов. Ожидание {e.seconds} секунд...")
            await asyncio.sleep(e.seconds)
            continue

        except Exception as e:
            print(f"Критическая ошибка при обработке @{channel}: {e}")
            continue

    print(f"\nПарсинг завершен. Всего сохранено: {total_posts} постов в файл '{OUTPUT_FILE}'")

    await client.disconnect()

if __name__ == '__main__':
    asyncio.run(main())
