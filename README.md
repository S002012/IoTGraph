# IotGraph 

Скрипт python для сбора и хранения данных для графиков в программе IotManager

## Установка для linux

Создать каталог   /var/apps/iotgraph
Скопировать все файлы
Установить права на запуск файлов build_iotgr.sh,run_iotgraph.sh
Отредактировать iotgraph.ini
Запустить генерацию контейнера build_iotgr.sh    (требуется доступ в Интернет)
Запустить на выполнение контейнер run_iotgraph.sh
Проверить docker ps -a 

## Для изменения конфига:
docker stop iotgraph
После внесения изменений 
docker start iotgraph 

## Удаление:
docker stop iotgraph

получить идентификатор контейнера
docker ps -a     
docker rm Идентификатор_контейнера

либо удалить все остановленные контейнер
docker system prune --volumes --all 


## Структура 

/var/apps/iotgraph - домашний каталог запуска контейнера  
iotgraph.py        - основной скрипт
iotgraph.ini       - файл настроек  (Внимание! Кодировка UTF-8 c BOM)
README.md          - справка
build_iotgr.sh     - скрипт генерации контейнера
run_iotgraph.sh    - скрипт запуска контейнера
Dockerfile         - инструкции генерации контейнера 
requirements.txt   - устанавливаемые дополнительные модули python
/log               - каталог для логов
/data              - каталог для хранения данных графиков











  
