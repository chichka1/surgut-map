# Автономная сборка Windows x64

Файлы `runtime.001`–`runtime.016` — последовательные части одного архива tar.xz. Оставьте их рядом с этим файлом. Скрипт `start.bat` собирает архив в порядке номеров и до распаковки проверяет SHA256.

- Размер архива 47 904 256 байт.
- SHA256 `d38c7f741c1196ee0f3007228787c6694c5e364ab5c101437b784dfc1226f50f`.
- Содержимое распаковывается в `.local/runtime`. База и пароли создаются отдельно при первом запуске.

## Состав и источники

- [Встраиваемый CPython 3.12.10 x64](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip) с локальными путями импорта и [зависимостями сервера](../backend/requirements.lock). Лицензии находятся в `python/LICENSE.txt` и каталогах пакетов.
- [PostgreSQL 17.8](https://www.postgresql.org/ftp/source/v17.8/) из [пакета EDB](https://get.enterprisedb.com/postgresql/postgresql-17.8-1-windows-x64-binaries.zip) и [PostGIS 3.7.0](https://download.osgeo.org/postgis/source/postgis-3.7.0.tar.gz) из [сборки OSGeo](https://download.osgeo.org/postgis/windows/pg17/postgis-bundle-pg17-3.7.0x64.zip). Включены компоненты для работы проекта и библиотеки времени выполнения, включая libnghttp2 из Git for Windows и Microsoft Visual C++ Runtime. Лицензии PostgreSQL и PostGIS находятся в `licenses`.
- Готовый интерфейс Nuxt из [frontend](../frontend) с локальной подложкой, шрифтами и подписями. Зависимости зафиксированы в [package-lock.json](../frontend/package-lock.json), тексты лицензий собраны в `licenses/npm.txt`.
- [Swagger UI 5.36.0](https://www.npmjs.com/package/swagger-ui-dist/v/5.36.0) с файлами LICENSE и NOTICE в каталоге `swagger`.

В комплект не входят средства разработки Node.js, npm, Git и pip. Для изменения и пересборки интерфейса используйте раздел для разработчиков в [README](../README.md).
