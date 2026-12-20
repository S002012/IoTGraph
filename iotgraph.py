#  version 1.3   05/01/2026
#  хранение данных графиков для IoTManager
#  добавлена проверка на число в приходящих графиках

import configparser,logging,time,json,sys,os
import paho.mqtt.client as mqtt
from datetime import datetime


def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"Failed to connect: {reason_code}. loop_forever() will retry connection")
            logging.info(f"Failed to connect: {reason_code}. loop_forever() will retry connection")
        else:
            logging.info("Connected successfully")

#обработка сообщений    
def on_message(client, userdata, message):

    # здесь проверим, если перешли в новый день, то сохранить вчерашние данные графиков и обнуляем текущие
    if iot.current_date!= datetime.now().astimezone().strftime('%d.%m.%Y'):
       date_format = "%d.%m.%Y"
       datetime_obj = datetime.strptime(iot.current_date, date_format)
       for key, val in iot.graph_items:
            iot.savedata(key,datetime_obj)
            iot.graph_dict[key] = {}  # все, обнулили текущие данные
       iot.current_date=datetime.now().strftime('%d.%m.%Y')

    #проверить время, если пришло, то сбросить в файл все старые данные, пока без обнуления
    currentdatetime = datetime.now()   
    timedelta = currentdatetime-iot.last_auto_save
        
    if int(timedelta.total_seconds()/60) >= int(iot.auto_save_delay):   
        for key, val in iot.graph_items:
            iot.savedata(key,currentdatetime)
        iot.last_auto_save=currentdatetime

        
    topic_item=message.topic.split("/")   # количество топиков может быть разным
    
    # выдача всего по команде HELLO
    if len(message.payload)==5 and message.payload.decode()[-5:]=="HELLO":
        mess_in=message.payload.decode().strip()  
        mess = ""
        order = 0
        logging.info("message:" +mess_in)
        #пробежались по всему списку графиков
        for key, val in iot.graph_items:
             topic=iot.get_topic_path()+key

             #формирование конфига для графиков из настроек 
             mess='{'+val+',"topic":"'+topic+'-graph","order":'+str(order)+'}'
             msg_info = client.publish(iot.get_config_topic(),mess,qos=1) # публикация конфига
             logging.info("publish: "+iot.get_config_topic()+"="+mess)
             order +=1

             #формирование конфига для поля даты графика
             data_dict = json.loads('{'+val+'}')    #из настроек выдергиваются данные и формируется конфиг
             mess='{"name":"inputDate","widget":"input","size":"small","color":"orange","type":"date","page":"'+data_dict['page']+'","topic":"'+topic+'-date","descr":"'+data_dict['descr']+'","order":'+str(order)+'}'
             msg_info = client.publish(iot.get_config_topic(),mess,qos=1)   # публикация конфига
             logging.info("publish: "+iot.get_config_topic()+"="+mess)
             order +=1

             # публикация дат для графиков
             mess='{"status":"'+iot.var_date_items[key+"-date"]+'"}'
             topic_d=topic+"-date/status"    #название поля+ текст -date
             msg_info = client.publish(topic_d,mess,qos=1)
             logging.info("publish: "+topic_d+"="+mess)

             # публикация графиков
             topic_g=topic+"-graph/status"    #название поля+ текст -graph
             var_gr=str(iot.var_graph_items[key]).replace("'",'"')
             mess = '{"maxCount":86400,"topic":"'+topic+'-graph","status":'+var_gr+'}'
             msg_info = client.publish(topic_g,mess,qos=1)
             logging.info("publish: "+topic_g+"="+mess)
        return
    if message.topic[-7:] == "control":   # пришла команда на изменение
       mess_in=message.payload.decode().strip()
       
       if topic_item[3] in iot.var_date_items.keys():   #, работаем с датами, имя поля даты есть в списке
          logging.info("message:" +mess_in)
          try:   #проверка на правильный формат
             res = bool(datetime.strptime(mess_in,'%d.%m.%Y'))
          except ValueError:
             res = False
          if res == False:
             mess_in=""      # обнуление, если неправильный формат     
          
          if mess_in == "":   # пустая дата, тоже бывает, перебивка на текущую
              iot.var_date_items[topic_item[3]]=datetime.now().strftime('%d.%m.%Y')
          else:
              iot.var_date_items[topic_item[3]]=message.payload.decode()  # запомнили, должна быть дата через точки
          # перепубликация дат для графиков
          mess='{"status":"'+str(iot.var_date_items[topic_item[3]])+'"}'
          topic=iot.get_topic_path()+topic_item[3]+"/status"
          msg_info = client.publish(topic,mess,qos=1)
          logging.info("publish: "+topic+"="+mess)

          #если не текущая дата, то нужно загрузиться из файла
          dt_object = datetime.strptime(iot.var_date_items[topic_item[3]],'%d.%m.%Y')
          
          topic_i=topic_item[3].replace("-date","")
          # print(topic_item[3],iot.var_date_items[topic_item[3]])      
          if iot.var_date_items[topic_item[3]]!= datetime.now().strftime('%d.%m.%Y'):
             print(topic_i,dt_object)     
             iot.loaddata(topic_i,dt_object)     # из файла
             
          else:
             iot.var_graph_items[topic_i]=str(iot.graph_dict[topic_i]).replace("'",'"')   # из буфера текущих данных  
          #print ("control:",iot.var_graph_items[topic_i])

          # публикация графика для текущего обновления даты, правда, в программе обновляется только более поздние даты
          topic_i=topic_item[3].replace("-date","")     
          topic_g=iot.get_topic_path()+topic_i+"-graph/status"    #название поля+ текст -graph
          var_gr=str(iot.var_graph_items[topic_i]).replace("'",'"')
          mess = '{"maxCount":86400,"topic":"'+iot.get_topic_path()+topic_i+'-graph","status":'+var_gr+'}'
          msg_info = client.publish(topic_g,mess,qos=1)
          #print("публикация графика:", topic_i, iot.var_date_items[topic_item[3]])
          #print(topic_g,mess)
          logging.info("publish: "+topic_g+"="+mess)
    #если вдруг значение новое (на bluetooth датчиках через event)пробежались по всему списку графиков
    if message.topic[-6:] == "status" or message.topic[-5:] == "event":   # пришел статус, если наш, то запомнить
       # проверка на поля данных
       for key, val in iot.graph_items:
          if topic_item[3]==key:   #имя поля есть в списке графиков  (данные)
             mess_in=message.payload.decode().strip()
             data_dict1 = json.loads(mess_in)
             val1=0
             #print(message.topic,message.payload)
             #Внимание, преобразование данных в float()
             #print(data_dict1)
             try:
                if "status" in data_dict1.keys():
                   val1=float(data_dict1["status"])
                elif "val"  in data_dict1.keys():
                   val1=float(data_dict1["val"])
                else:
                   break
             except:
                break     #  может прийти не число, тогда нам не нужно
             #проверка, если последнее значение было тоже самое, то не будем в график совать
             if iot.last_var_value[key]==val1:
                break
             iot.last_var_value[key]=val1
             #данные текущего дня   
             iot.graph_dict[key].append({"x":int(datetime.now().timestamp()),"y1":val1})
             # для публикации в график только последнего значения
             buff={}
             buff={"x":int(datetime.now().timestamp()),"y1":val1}
                         
             # если отображается график для текущей даты, то сразу можно обновить, но только для текущей даты
             if iot.var_date_items[key+"-date"] == datetime.now().strftime('%d.%m.%Y'):
               topic=iot.get_topic_path()+key          
               iot.var_graph_items[key] = str(iot.graph_dict[key])  #изменения перебили для вывода графика
               # публикация графика для текущего обновления
               topic_i=topic_item[3]
               topic_g=iot.get_topic_path()+topic_i+"-graph/status"    #название поля+ текст -graph
               # полное обновление графика 
               #var_gr=str(iot.var_graph_items[topic_i]).replace("'",'"')  
               #обновление только последних данных
               var_gr="["+str(buff).replace("'",'"')+"]"  
               mess = '{"maxCount":86400,"topic":"'+iot.get_topic_path()+topic_i+'-graph","status":'+var_gr+'}'
               msg_info = client.publish(topic_g,mess,qos=1)
               logging.info("publish: "+topic_g+"="+mess)
               #print ("publish: "+topic_g+"="+mess)

#правильное преобразование путей
def file_path(relative_path):
    dir = os.path.dirname(os.path.abspath(__file__))
    split_path = relative_path.split("/")
    new_path = os.path.join(dir, *split_path)
    return new_path

class IotGraph:
    def __init__(self):
        #здесь будут храниться данные графиков для текущего дня
        self.graph_dict = {}
        #хранение параметров дат для каждого графика, по умолчанию устанавливается текущая
        self.var_date_items = {}
        self.var_graph_items= {}  # данные для публикации графиков
        self.last_var_value=  {}  # последнее значение
        
        # для текущей даты выдача графика из памяти, для остальных дат из файла
        self.current_date = datetime.now().astimezone().strftime('%d.%m.%Y')

    def loadconfig(self):
        config = configparser.RawConfigParser()
        config.optionxform = str
        config.read("iotgraph.ini",encoding="utf-8-sig")
        self.broker=config.get( 'mqtt','broker')    # mqtt  брокер
        self.port=config.get( 'mqtt','port')        # порт 
        self.prefix=config.get( 'mqtt','prefix')
        self.deviceid=config.get( 'mqtt','deviceid') 
        self.username=config.get( 'mqtt','username')
        self.password=config.get( 'mqtt','password')
        self.graph_items = config.items( "graphs" )   # список графиков
        #print(self.graph_items)
        self.logger=config.get( 'main','logger')
        self.logger_file_name=config.get( 'main','logger_file_name')
        self.data_file_path=config.get( 'main','data_file_path')
        self.auto_save_delay=config.get( 'main','auto_save_delay')  # в минутах
        self.last_auto_save=datetime.now()   # пошел отсчет до автосохранения
       
        # начальная установка текущей даты  в настройки каждого графика
        for key, var in self.graph_items:
           #добавление ключа - дата     
           self.var_date_items[key+"-date"]=datetime.now().strftime('%d.%m.%Y')

           # сюда накидываются данные из переменных для графиков текущей даты
           globals()[key] = []
           self.graph_dict[key]=globals()[key]

           # здесь будут храниться данные графиков, если дата не текущая
           globals()[key+"_g"] = []
           self.var_graph_items[key]=globals()[key+"_g"]

           # здесь будут храниться последние значения
           globals()[key+"_v"] = []
           self.last_var_value[key]=globals()[key+"_v"]

    def get_config_topic(self):
        return self.prefix+"/"+self.deviceid+"/config"

    def get_topic_path(self):   # общий путь к топикам
        return self.prefix+"/"+self.deviceid+"/"

    def loaddata(self,key_param,currentdatetime_param):
       
        file_name=self.data_file_path+key_param+"_"+currentdatetime_param.strftime('%d.%m.%Y')+".txt"   # ключ+ дата  имя файла
        if os.path.exists(file_path(file_name)): 
            f = open(file_path(file_name), "rt")
            fline=f.readline()
            f.close();
            if fline=="{}":    # грузить ничего не нужно, все пусто, нужно обнулить
               logging.info("No data loaded from file: "+file_name)	       
            self.var_graph_items[key_param]=fline
        
            #  если дата текущая, то загружаем в текущие данные, если есть что грузить    
            if currentdatetime_param.strftime('%d.%m.%Y')==datetime.now().strftime('%d.%m.%Y'):
                 if fline !="{}":
                      self.graph_dict[key_param]=json.loads(self.var_graph_items[key_param])
        else:
            self.var_graph_items[key_param]="[]"     
        
    #сохранение текущих данных в файл    
    def savedata(self,key_param,currentdatetime_param):
        #print("savedata key = "+key_param,"currentdatetime = "+str(currentdatetime_param))
        
        file_name=self.data_file_path+key_param+"_"+currentdatetime_param.strftime('%d.%m.%Y')+".txt"   # ключ+ дата  имя файла
        f = open(file_path(file_name), "wt")
        f.write(str(iot.graph_dict[key_param]).replace("'",'"'))
        f.close();
        logging.info("savedata to file: "+file_name)
        
        
##  начало здесь

client = ""
iot=IotGraph()
# установка начальных значений        
iot.loadconfig()


logging.basicConfig(level=logging.INFO, filename=file_path(iot.logger_file_name),filemode="a",
                    format="%(asctime)s %(levelname)s %(message)s")
# логгирование выключено
if iot.logger!="true":
   logging.disable(level=logging.INFO)


logging.info("Starting")


logger = logging.getLogger(__name__)
logging.info("Connecting to: "+iot.broker+":"+iot.port)

#  подключение к mqtt брокеру
#  Внимание! идентификатор устройства должен быть уникальным внутри брокера
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, iot.deviceid)
client.enable_logger(logger)
client.username=iot.username
client.password=iot.password

client.on_connect=on_connect  #bind call back function
client.on_message = on_message

client.user_data_set([])

try:
   client.connect(iot.broker,int(iot.port),60)  #connect to broker
except Exception as error:
    print(f"Error connection : {error}")
    logging.info("Error connection : {error}")
    sys.exit()
time.sleep(1) # Wait for connection setup to complete
#загрузка данных, если были уже какие-то
curdate=datetime.now()
for key, var in iot.graph_items:
    iot.loaddata(key,curdate)

client.subscribe(iot.prefix+"/#", 0)   #подписка на все топики ниже префикса
#основной цикл
#client.loop_forever()    
run = True
while run:
    rc = client.loop(timeout=1.0)
    if rc != 0:
        # need to handle error, possible reconnecting or stopping the application
        # после перезапуска нормальный reconnect будет
        sys.exit()




