import asyncio
import telebot
import requests
import sqlite3
import os
import threading
import time
import datetime
from dotenv import load_dotenv
from telebot.async_telebot import AsyncTeleBot
#создаем подключение
load_dotenv()
con = sqlite3.connect("database.db") 
bot = AsyncTeleBot(os.environ.get('API_TOKEN'))

def get_weather(latitude, longitude):
    request = requests.get(f'https://api.openweathermap.org/data/2.5/weather?lat={latitude}&lon={longitude}&units=metric&appid={os.environ.get('API_KEY')}')
    data = request.json()
    return data

#получем курсор
cursor = con.cursor()

#кавычки используем для переноса на другую строку
#ИНДВИДУАЛЬНЫЙ КЛЮЧ ДЛЯ ПОЛЬЗОВАТЕЛЯ
cursor.execute('''
CREATE TABLE IF NOT EXISTS Users(
    id TEXT PRIMARY KEY,
    latitude REAL,
    longitude REAL,
    time INTEGER  
               )
''')
con.commit()

@bot.message_handler(commands=['start', 'help'])
async def send_welcome_message(message):
    print(message.from_user.id)
    cursor = con.cursor()
    cursor.execute('''
INSERT INTO Users(id)
                   VALUES(?)
                   ON CONFLICT (id) DO NOTHING
''',(message.from_user.id,))
    
    con.commit()
     
    await bot.reply_to(message, "Пр. Скинь гео по-братски")
#обработка сообщений с геолокацией
@bot.message_handler(content_types=['location'])
async def handler_location(message):
    latitude = message.location.latitude
    longitude = message.location.longitude
    
    cursor = con.cursor()

    cursor.execute('''
UPDATE Users SET latitude = ?, longitude = ? WHERE id = ?
''',(latitude, longitude, message.from_user.id,))
    
    con.commit()
     
    await bot.reply_to(message, "а теперь кинь по-братки свое время")
@bot.message_handler(func=lambda message: True)
async def echo_message(message):
    cursor = con.cursor()
    try:
        if int(message.text) > 23 or int(message.text) < 0:
            return bot.reply_to(message, 'Напишите время только час(0-23)')
        time = int(message.text)

        cursor.execute('''
UPDATE Users SET time = ? WHERE id = ?
''',(time, message.from_user.id,))
    
        con.commit()
    except:
        
        return await bot.reply_to(message, 'Напиши корректно время')
        


    await bot.reply_to(message, 'Поздравляю! Вы зарегистрированы')


async def send_weather():
    time.sleep(60)
    conf = sqlite3.connect("database.db") 
    while True:
        curcora = conf.cursor()
        #получает текующий час
        hour = datetime.datetime.now().hour
        #получем всех пользователей, которые выбрали текующий час
        curcora.execute('''
            SELECT * FROM Users WHERE time = ?
            ''',(hour,))
        
        #получение выдачи команды SQL
        users=curcora.fetchall()
        #перебираем всех пользователей, которые выбрали это время
        for user in users:
            data = get_weather(user[1], user[2])
            await bot.send_message(user[0], f'Погода в {data["name"]} \n Температура: {data["main"]["temp"]} ')
        time.sleep(3600)


def background():
    #запускаем асинхронную функцию в отдельном синхронном потоке
    asyncio.run(send_weather())
#создаем отдельный поток(не блокируем поток бота)
thread = threading.Thread(target=background)
thread.daemon = True
thread.start()


asyncio.run(bot.polling())

