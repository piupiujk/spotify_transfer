import os
import sys
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from dotenv import load_dotenv
import time
import json
from datetime import datetime

# Проверка наличия необходимых модулей
try:
    load_dotenv()
except ImportError:
    print(
        "❌ Модуль python-dotenv не установлен. Установите его: pip install python-dotenv")
    sys.exit(1)


class SpotifyTransfer:
    def __init__(self, force_new_auth=False):
        self.check_environment()
        self.transfer_log = {
            'timestamp': datetime.now().isoformat(),
            'saved_tracks': [],
            'playlists': [],
            'created_playlists': []
        }

        if force_new_auth:
            self.clear_auth_cache()

        try:
            print("🔐 Авторизация для СТАРОГО аккаунта...")
            print("Пожалуйста, войдите в СТАРЫЙ аккаунт Spotify")
            time.sleep(2)

            # Авторизация для старого аккаунта с правильными scope
            self.old_sp = self.get_authenticated_spotify(
                username=os.getenv('OLD_USERNAME'),
                cache_path='.cache-old',
                scopes='user-library-read playlist-read-private playlist-read-collaborative',
                account_type="СТАРОГО"
            )

            print("\n🔐 Авторизация для НОВОГО аккаунта...")
            print(
                "Пожалуйста, ВЫЙДИТЕ из текущего аккаунта и войдите в НОВЫЙ аккаунт Spotify")
            print("После выхода нажмите Enter чтобы продолжить...")
            input()

            # Авторизация для нового аккаунта с правильными scope
            self.new_sp = self.get_authenticated_spotify(
                username=os.getenv('NEW_USERNAME'),
                cache_path='.cache-new',
                scopes='user-library-modify playlist-modify-public playlist-modify-private',
                account_type="НОВОГО"
            )

            # Проверяем аккаунты
            self.check_accounts_different()

        except Exception as e:
            print(f"❌ Ошибка авторизации: {e}")
            sys.exit(1)

    def get_authenticated_spotify(self, username, cache_path, scopes,
                                  account_type):
        """Получить аутентифицированный экземпляр Spotify с принудительным запросом"""
        # Удаляем старый кэш если существует
        if os.path.exists(cache_path):
            os.remove(cache_path)

        print(
            f"🔄 Запрашиваем разрешения для {account_type} аккаунта: {scopes}")

        # Создаем OAuth менеджер
        auth_manager = SpotifyOAuth(
            client_id=os.getenv('SPOTIPY_CLIENT_ID'),
            client_secret=os.getenv('SPOTIPY_CLIENT_SECRET'),
            redirect_uri=os.getenv('SPOTIPY_REDIRECT_URI'),
            scope=scopes,
            username=username,
            cache_path=cache_path,
            show_dialog=True  # Принудительно показывать диалог авторизации
        )

        # Получаем токен (это вызовет авторизацию в браузере)
        try:
            token_info = auth_manager.get_access_token(as_dict=False)
            if not token_info:
                print(
                    f"❌ Не удалось получить токен для {account_type} аккаунта")
                sys.exit(1)

            print(f"✅ Успешная авторизация для {account_type} аккаунта")

        except Exception as e:
            print(f"❌ Ошибка авторизации для {account_type} аккаунта: {e}")
            sys.exit(1)

        return spotipy.Spotify(auth_manager=auth_manager)

    def check_accounts_different(self):
        """Проверить, что аккаунты разные по внутреннему ID Spotify"""
        try:
            old_user = self.old_sp.current_user()
            new_user = self.new_sp.current_user()

            old_user_id = old_user['id']
            new_user_id = new_user['id']
            old_display_name = old_user.get('display_name', 'N/A')
            new_display_name = new_user.get('display_name', 'N/A')

            print(f"\n🔍 Результаты проверки аккаунтов:")
            print(f"📌 Старый аккаунт: {old_display_name} (ID: {old_user_id})")
            print(f"📌 Новый аккаунт: {new_display_name} (ID: {new_user_id})")

            if old_user_id == new_user_id:
                print("\n❌ ОШИБКА: Оба входа ведут в один и тот же аккаунт!")
                response = input("\n🚨 ВСЕ РАВНО продолжить? (y/n): ")
                if response.lower() != 'y':
                    print("Отмена операции...")
                    sys.exit(1)
                else:
                    print("Продолжаем по вашему желанию...")
            else:
                print("✅ Аккаунты разные, можно продолжать перенос")

        except Exception as e:
            print(f"⚠️  Ошибка при проверке аккаунтов: {e}")
            print("Продолжаем с предположением, что аккаунты разные...")

    def clear_auth_cache(self):
        """Очистить кэш авторизации"""
        cache_files = ['.cache-old', '.cache-new']
        for cache_file in cache_files:
            if os.path.exists(cache_file):
                os.remove(cache_file)
                print(f"✓ Удален файл кэша: {cache_file}")

    def check_environment(self):
        """Проверить наличие необходимых переменных окружения"""
        required_vars = [
            'SPOTIPY_CLIENT_ID',
            'SPOTIPY_CLIENT_SECRET',
            'SPOTIPY_REDIRECT_URI',
            'OLD_USERNAME',
            'NEW_USERNAME'
        ]

        missing_vars = []
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)

        if missing_vars:
            print("❌ Отсутствуют необходимые переменные окружения:")
            for var in missing_vars:
                print(f"  - {var}")
            print("\nСоздайте файл .env с следующими переменными:")
            print("SPOTIPY_CLIENT_ID=ваш_client_id")
            print("SPOTIPY_CLIENT_SECRET=ваш_client_secret")
            print("SPOTIPY_REDIRECT_URI=http://localhost:8888/callback")
            print("OLD_USERNAME=старый_username")
            print("NEW_USERNAME=новый_username")
            sys.exit(1)

    def get_all_saved_tracks(self):
        """Получить все сохраненные треки из библиотеки"""
        print("📀 Получение сохраненных треков...")
        all_tracks = []
        offset = 0
        limit = 50

        while True:
            try:
                results = self.old_sp.current_user_saved_tracks(limit=limit,
                                                                offset=offset)
                tracks = results['items']

                if not tracks:
                    break

                track_uris = [item['track']['uri'] for item in tracks if
                              item['track']]
                all_tracks.extend(track_uris)

                print(f"Загружено {len(all_tracks)} треков...")

                if len(tracks) < limit:
                    break

                offset += limit
                time.sleep(
                    0.1)  # Небольшая задержка чтобы не превысить лимиты API

            except Exception as e:
                print(f"❌ Ошибка при загрузке треков: {e}")
                break

        print(f"✅ Всего найдено {len(all_tracks)} сохраненных треков")
        return all_tracks

    def get_all_playlists(self):
        """Получить все плейлисты пользователя"""
        print("🎵 Получение плейлистов...")
        playlists = []
        results = self.old_sp.current_user_playlists(limit=50)
        playlists.extend(results['items'])

        while results['next']:
            try:
                results = self.old_sp.next(results)
                playlists.extend(results['items'])
                print(f"Загружено {len(playlists)} плейлистов...")
            except Exception as e:
                print(f"❌ Ошибка при загрузке плейлистов: {e}")
                break

        # Исключаем плейлисты Spotify и оставляем только пользовательские
        old_user_id = self.old_sp.current_user()['id']
        user_playlists = [p for p in playlists if
                          p['owner']['id'] == old_user_id]

        print(f"✅ Найдено {len(user_playlists)} пользовательских плейлистов")
        return user_playlists

    def get_playlist_tracks(self, playlist_id):
        """Получить все треки из плейлиста"""
        track_uris = []
        offset = 0
        limit = 100

        while True:
            try:
                results = self.old_sp.playlist_tracks(playlist_id, limit=limit,
                                                      offset=offset)
                tracks = results['items']

                if not tracks:
                    break

                batch_uris = [item['track']['uri'] for item in tracks if
                              item['track']]
                track_uris.extend(batch_uris)

                if len(tracks) < limit:
                    break

                offset += limit
                time.sleep(0.1)

            except Exception as e:
                print(f"❌ Ошибка при загрузке треков плейлиста: {e}")
                break

        return track_uris

    def check_playlist_exists(self, playlist_name):
        """Проверить, существует ли плейлист с таким именем"""
        try:
            playlists = self.new_sp.current_user_playlists(limit=50)
            for playlist in playlists['items']:
                if playlist['name'] == playlist_name:
                    return True
            return False
        except:
            return False

    def create_playlist(self, name, description="", public=False):
        """Создать новый плейлист"""
        # Проверяем, нет ли уже плейлиста с таким именем
        final_name = name
        if self.check_playlist_exists(name):
            print(
                f"⚠️  Плейлист '{name}' уже существует, добавляю (Copy) к имени")
            final_name = f"{name} (Copy)"

        try:
            user_id = self.new_sp.current_user()['id']
            playlist = self.new_sp.user_playlist_create(
                user=user_id,
                name=final_name,
                public=public,
                description=description
            )

            playlist_info = {
                'id': playlist['id'],
                'name': playlist['name'],
                'original_name': name,
                'tracks_count': 0
            }

            self.transfer_log['created_playlists'].append(playlist_info)
            return playlist['id'], playlist['name']

        except Exception as e:
            print(f"❌ Ошибка при создании плейлиста: {e}")
            return None, None

    def add_tracks_to_playlist(self, playlist_id, track_uris):
        """Добавить треки в плейлист"""
        if not track_uris:
            return

        for i in range(0, len(track_uris), 100):
            batch = track_uris[i:i + 100]
            try:
                self.new_sp.playlist_add_items(playlist_id, batch)
                print(
                    f"✅ Добавлено {min(i + 100, len(track_uris))}/{len(track_uris)} треков")
                time.sleep(1)
            except Exception as e:
                print(f"❌ Ошибка при добавлении треков: {e}")

    def save_tracks(self, track_uris):
        """Сохранить треки в библиотеку"""
        if not track_uris:
            return

        # Разбиваем на батчи по 50 треков
        for i in range(0, len(track_uris), 50):
            batch = track_uris[i:i + 50]
            try:
                self.new_sp.current_user_saved_tracks_add(batch)
                print(
                    f"💾 Сохранено {min(i + 50, len(track_uris))}/{len(track_uris)} треков в библиотеку")
                time.sleep(1)
            except Exception as e:
                print(f"❌ Ошибка при сохранении треков: {e}")

        self.transfer_log['saved_tracks'] = track_uris

    def transfer_saved_tracks(self):
        """Перенести сохраненные треки"""
        print("\n=== 📀 ПЕРЕНОС СОХРАНЕННЫХ ТРЕКОВ ===")
        track_uris = self.get_all_saved_tracks()
        if track_uris:
            self.save_tracks(track_uris)
            print("✅ Сохраненные треки перенесены!")
        else:
            print("ℹ️  Нет сохраненных треков для переноса")

    def transfer_playlists(self):
        """Перенести все плейлисты"""
        print("\n=== 🎵 ПЕРЕНОС ПЛЕЙЛИСТОВ ===")
        playlists = self.get_all_playlists()

        if not playlists:
            print("ℹ️  Нет плейлистов для переноса")
            return

        for playlist in playlists:
            print(f"\n🔄 Обработка плейлиста: {playlist['name']}")

            # Получаем треки плейлиста
            track_uris = self.get_playlist_tracks(playlist['id'])

            if track_uris:
                # Создаем новый плейлист
                new_playlist_id, final_name = self.create_playlist(
                    name=playlist['name'],
                    description=f"Перенесено из старого аккаунта. {playlist.get('description', '')}",
                    public=playlist['public']
                )

                if new_playlist_id:
                    # Добавляем треки
                    self.add_tracks_to_playlist(new_playlist_id, track_uris)

                    # Обновляем информацию в логе
                    for pl in self.transfer_log['created_playlists']:
                        if pl['id'] == new_playlist_id:
                            pl['tracks_count'] = len(track_uris)
                            pl['original_playlist'] = {
                                'name': playlist['name'],
                                'id': playlist['id']
                            }

                    print(
                        f"✅ Плейлист '{final_name}' перенесен ({len(track_uris)} треков)")
                else:
                    print(
                        f"❌ Не удалось создать плейлист '{playlist['name']}'")
            else:
                print(f"ℹ️  Плейлист '{playlist['name']}' пуст")

    def save_transfer_log(self):
        """Сохранить лог переноса"""
        filename = f"transfer_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.transfer_log, f, ensure_ascii=False, indent=2)
            print(f"📝 Лог переноса сохранен в файл: {filename}")
            return filename
        except Exception as e:
            print(f"❌ Ошибка при сохранении лога: {e}")
            return None

    def run_full_transfer(self):
        """Запустить полный перенос"""
        print("🚀 Начинаем перенос данных между аккаунтами Spotify...")

        try:
            self.transfer_saved_tracks()
            self.transfer_playlists()

            # Сохраняем лог переноса
            log_file = self.save_transfer_log()
            print(f"\n🎉 ПЕРЕНОС ЗАВЕРШЕН УСПЕШНО!")
            if log_file:
                print(f"📋 Лог сохранен в: {log_file}")
            print(
                "↩️  Для отмены выполните: python spotify_transfer.py --undo")

        except Exception as e:
            print(f"\n❌ Произошла ошибка: {str(e)}")


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description='Перенос данных между аккаунтами Spotify')
    parser.add_argument('--undo', action='store_true',
                        help='Отменить последний перенос')
    parser.add_argument('--log',
                        help='Указать конкретный файл лога для отмены')
    parser.add_argument('--check', action='store_true',
                        help='Проверить настройки')
    parser.add_argument('--clear-cache', action='store_true',
                        help='Очистить кэш авторизации')
    parser.add_argument('--new-auth', action='store_true',
                        help='Принудительная новая авторизация')

    args = parser.parse_args()

    if args.clear_cache:
        print("=== 🗑️ ОЧИСТКА КЭША АВТОРИЗАЦИИ ===")
        cache_files = ['.cache-old', '.cache-new']
        for cache_file in cache_files:
            if os.path.exists(cache_file):
                os.remove(cache_file)
                print(f"✅ Удален: {cache_file}")
            else:
                print(f"✅ Не найден: {cache_file} (уже удален)")
        return

    if args.check:
        print("=== 🔍 ПРОВЕРКА НАСТРОЕК ===")
        required_vars = [
            'SPOTIPY_CLIENT_ID',
            'SPOTIPY_CLIENT_SECRET',
            'SPOTIPY_REDIRECT_URI',
            'OLD_USERNAME',
            'NEW_USERNAME'
        ]

        for var in required_vars:
            value = os.getenv(var)
            status = "✅" if value else "❌"
            print(
                f"{status} {var}: {'установлена' if value else 'отсутствует'}")

        return

    try:
        # Используем принудительную авторизацию если указана опция
        transfer = SpotifyTransfer(force_new_auth=args.new_auth)

        if args.undo:
            transfer.undo_last_transfer(args.log)
        else:
            transfer.run_full_transfer()

    except KeyboardInterrupt:
        print("\n\n⏹️  Программа прервана пользователем")
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {e}")


if __name__ == "__main__":
    main()