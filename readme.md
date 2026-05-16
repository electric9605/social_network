Для запуска выполните команду:
docker-compose up --build

После успешного запуска API будет доступно по адресу:
http://localhost:8000

Для запуска тестов:
1. Откройте дополнительный терминал
2. Войдите в контейнер:
   docker exec -it social_network-web-1 bash
3. Запустите тесты:
   pytest app/tests/ --asyncio-mode=auto