# Данный проект помогает перенести треки и плейлисты с одного аккаунта Spotify в другой аккаунт Spotify
# ПРОЕКТ ВСЕ ЕЩЕ НАХОДИТСЯ В РАЗРАБОТКЕ

## Шаг 1: Установите все зависимости:
pip install -r requirements.txt

## Шаг 2: Создайте приложение в Spotify Developer Dashboard
Перейдите на https://developer.spotify.com/dashboard/

Создайте новое приложение

Запишите Client ID и Client Secret

В настройках приложения добавьте http://127.0.0.1:8888/callback в Redirect URIs

## Шаг 3: Создайте и заполните .env файл
Замените значения на свои:

SPOTIPY_CLIENT_ID - ваш Client ID

SPOTIPY_CLIENT_SECRET - ваш Client Secret

SPOTIPY_REDIRECT_URI=http://127.0.0.1:8888/callback (оставьте как есть)

OLD_USERNAME - username старого аккаунта

NEW_USERNAME - username нового аккаунта

## Шаг 4: Запустите программу
python spotify_transfer.py --new-auth

# Введите python spotify_transfer.py -h для просмотра всех команд
# Аккуратнее с плейлистами, они могут дублироваться, если видете, что создаются одинаковые плейлисты остановите программу
